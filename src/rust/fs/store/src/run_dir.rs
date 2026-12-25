// Copyright 2026 Pants project contributors (see CONTRIBUTORS.md).
// Licensed under the Apache License, Version 2.0 (see LICENSE).
use std::ffi::OsStr;
use std::fs::{self, File, Permissions};
use std::io::{self, ErrorKind};
use std::os::unix::fs::PermissionsExt;
use std::path::{Path, PathBuf};
use std::thread::{self, JoinHandle};

use parking_lot::Mutex;

use crate::immutable_inputs::IMMUTABLE_INPUTS_PREFIX;

const RUN_DIR_PREFIX: &str = "pants-run-";
/// Locked by the process that owns the directory for as long as it lives: the kernel drops the lock however that
/// process ends, so a directory whose lock is free belongs to a dead run.
const OWNER: &str = "owner";
const KEPT_SUFFIX: &str = ".kept";

///
/// The one directory that holds everything a scheduler writes for its processes: their sandboxes and the immutable
/// inputs linked into them.
///
/// It is removed by `remove`, or when dropped. A process that is killed does neither, so creating a RunDir also
/// removes the directories next to it whose owner is dead. What was deliberately kept (see `keep_in_run_dir`)
/// survives both.
///
pub struct RunDir {
    path: PathBuf,
    live: Mutex<Option<Live>>,
}

struct Live {
    // Holds the lock on the OWNER file.
    _owner: File,
    dead_runs_removal: JoinHandle<()>,
}

impl RunDir {
    pub fn new(base: &Path) -> Result<Self, String> {
        let (path, owner) = Self::create(base).map_err(|e| {
            format!(
                "Failed to create a run directory in {}: {e}",
                base.display()
            )
        })?;
        // It can hold gigabytes, so the new run does not wait for it to start.
        let base = base.to_owned();
        let dead_runs_removal = thread::spawn(move || remove_dead_runs(&base));
        Ok(Self {
            path,
            live: Mutex::new(Some(Live {
                _owner: owner,
                dead_runs_removal,
            })),
        })
    }

    fn create(base: &Path) -> io::Result<(PathBuf, File)> {
        fs::create_dir_all(base)?;
        let dir = tempfile::Builder::new()
            .prefix(RUN_DIR_PREFIX)
            .tempdir_in(base)?;
        // Locked before it gets its name: another run must never find this one's owner file unlocked.
        let unlocked = dir.path().join("owner.new");
        let owner = File::create(&unlocked)?;
        // On a filesystem without locks no other run can tell whether this one lives, so none may find an owner file.
        if owner.lock().is_ok() {
            fs::rename(unlocked, dir.path().join(OWNER))?;
        }
        Ok((dir.keep(), owner))
    }

    pub fn path(&self) -> &Path {
        &self.path
    }

    ///
    /// Removes the directory, except for what was kept in it. Returns once the directories of dead runs are removed
    /// too. Does nothing the second time.
    ///
    pub fn remove(&self) {
        let Some(live) = self.live.lock().take() else {
            return;
        };
        log_failure(&self.path, remove_run_dir(&self.path));
        let _ = live.dead_runs_removal.join();
    }
}

impl Drop for RunDir {
    fn drop(&mut self) {
        self.remove();
    }
}

///
/// Marks an entry of a run directory as kept: neither the end of the run nor a later run removes it, nor the
/// immutable inputs that it links to.
///
pub fn keep_in_run_dir(entry: &Path) -> io::Result<()> {
    File::create(kept_marker(entry)).map(|_| ())
}

fn kept_marker(entry: &Path) -> PathBuf {
    let mut marker = entry.as_os_str().to_owned();
    marker.push(KEPT_SUFFIX);
    marker.into()
}

fn remove_dead_runs(base: &Path) {
    let Ok(entries) = fs::read_dir(base) else {
        return;
    };
    for entry in entries.flatten() {
        if !starts_with(&entry.file_name(), RUN_DIR_PREFIX) {
            continue;
        }
        // Without an owner file, a run directory is still being created, or holds only what a finished run kept.
        let Ok(owner) = File::open(entry.path().join(OWNER)) else {
            continue;
        };
        if owner.try_lock().is_ok() {
            log_failure(&entry.path(), remove_run_dir(&entry.path()));
        }
    }
}

fn log_failure(run_dir: &Path, result: io::Result<()>) {
    if let Err(e) = result {
        log::warn!("Could not remove all of {}: {e}", run_dir.display());
    }
}

fn starts_with(name: &OsStr, prefix: &str) -> bool {
    name.as_encoded_bytes().starts_with(prefix.as_bytes())
}

/// The caller holds the lock on the directory's owner file, which goes last: if this is cut short, the next run sees a
/// dead run's directory and finishes it.
fn remove_run_dir(run_dir: &Path) -> io::Result<()> {
    let mut kept = Vec::new();
    let mut removable = Vec::new();
    for entry in fs::read_dir(run_dir)? {
        let path = entry?.path();
        if path.extension() == Some(OsStr::new("kept")) {
            continue;
        }
        if kept_marker(&path).exists() {
            kept.push(path);
        } else if path.is_dir() {
            removable.push(path);
        }
    }
    if !kept.is_empty() {
        removable.retain(|path| {
            !path
                .file_name()
                .is_some_and(|name| starts_with(name, IMMUTABLE_INPUTS_PREFIX))
        });
    }

    let mut result = Ok(());
    for path in removable {
        result = result.and(remove_tree(&path));
    }
    result?;

    if kept.is_empty() {
        return remove_tree(run_dir);
    }
    match fs::remove_file(run_dir.join(OWNER)) {
        Err(e) if e.kind() != ErrorKind::NotFound => return Err(e),
        _ => {}
    }
    for path in kept {
        fs::remove_file(kept_marker(&path))?;
    }
    Ok(())
}

/// Removes a tree whose directories may be read-only, as those of immutable inputs are: their entries can only be
/// removed once they are writable. Tolerates that something else removes parts of it at the same time.
fn remove_tree(path: &Path) -> io::Result<()> {
    match make_directories_writable(path).and_then(|()| fs::remove_dir_all(path)) {
        Err(e) if e.kind() == ErrorKind::NotFound => Ok(()),
        result => result,
    }
}

fn make_directories_writable(dir: &Path) -> io::Result<()> {
    let mode = fs::symlink_metadata(dir)?.permissions().mode();
    if mode & 0o700 != 0o700 {
        fs::set_permissions(dir, Permissions::from_mode(mode | 0o700))?;
    }
    for entry in fs::read_dir(dir)? {
        let entry = entry?;
        if entry.file_type()?.is_dir() {
            match make_directories_writable(&entry.path()) {
                Err(e) if e.kind() == ErrorKind::NotFound => {}
                result => result?,
            }
        }
    }
    Ok(())
}
