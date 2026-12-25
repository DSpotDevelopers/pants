// Copyright 2026 Pants project contributors (see CONTRIBUTORS.md).
// Licensed under the Apache License, Version 2.0 (see LICENSE).
use std::fs::{self, Permissions};
use std::os::unix::fs::PermissionsExt;
use std::path::{Path, PathBuf};

use tempfile::TempDir;

use crate::{RunDir, keep_in_run_dir};

/// A sandbox, and an immutable input: a tree of files in read-only directories.
fn fill(run_dir: &Path) -> (PathBuf, PathBuf) {
    let sandbox = run_dir.join("pants-sandbox-abc");
    fs::create_dir_all(&sandbox).unwrap();
    fs::write(sandbox.join("out.txt"), "output").unwrap();

    let input = run_dir.join("immutable_inputsabc/tool");
    fs::create_dir_all(input.join("lib")).unwrap();
    fs::write(input.join("lib/index.js"), "module").unwrap();
    for dir in [input.join("lib"), input.clone()] {
        fs::set_permissions(dir, Permissions::from_mode(0o555)).unwrap();
    }
    (sandbox, input)
}

/// What a killed run leaves: its directory with its owner file, which nothing locks any more.
fn dead_run(base: &Path) -> PathBuf {
    let dead = base.join("pants-run-dead");
    fs::create_dir(&dead).unwrap();
    fs::write(dead.join("owner"), "").unwrap();
    dead
}

fn entries(dir: &Path) -> Vec<String> {
    let mut names: Vec<_> = fs::read_dir(dir)
        .unwrap()
        .map(|entry| entry.unwrap().file_name().into_string().unwrap())
        .collect();
    names.sort();
    names
}

#[test]
fn a_run_removes_its_directory_and_the_read_only_inputs_in_it() {
    let base = TempDir::new().unwrap();
    let run_dir = RunDir::new(base.path()).unwrap();
    fill(run_dir.path());

    run_dir.remove();
    assert_eq!(entries(base.path()), Vec::<String>::new());
    // Dropping it later, or removing it again, finds nothing to do.
    run_dir.remove();
}

#[test]
fn a_dropped_run_directory_is_removed() {
    let base = TempDir::new().unwrap();
    fill(RunDir::new(base.path()).unwrap().path());
    assert_eq!(entries(base.path()), Vec::<String>::new());
}

#[test]
fn a_new_run_removes_what_a_dead_run_left_and_nothing_else() {
    let base = TempDir::new().unwrap();
    let live = RunDir::new(base.path()).unwrap();
    let (live_sandbox, live_input) = fill(live.path());
    let dead = dead_run(base.path());
    fill(&dead);
    let foreign = base.path().join("somebody-elses");
    fs::create_dir(&foreign).unwrap();
    // A run that has created its directory, but not yet its locked owner file.
    let starting = base.path().join("pants-run-starting");
    fs::create_dir(&starting).unwrap();

    RunDir::new(base.path()).unwrap().remove();

    assert!(!dead.exists());
    assert!(live_sandbox.join("out.txt").exists());
    assert!(live_input.join("lib/index.js").exists());
    assert!(foreign.exists());
    assert!(starting.exists());
}

#[test]
fn a_kept_sandbox_and_its_inputs_survive_the_end_of_their_run_and_later_runs() {
    let base = TempDir::new().unwrap();
    let run_dir = RunDir::new(base.path()).unwrap();
    let (sandbox, input) = fill(run_dir.path());
    let passing = run_dir.path().join("pants-sandbox-passing");
    fs::create_dir(&passing).unwrap();
    keep_in_run_dir(&sandbox).unwrap();

    run_dir.remove();
    RunDir::new(base.path()).unwrap().remove();

    assert_eq!(
        entries(run_dir.path()),
        vec!["immutable_inputsabc", "pants-sandbox-abc"]
    );
    assert!(sandbox.join("out.txt").exists());
    assert!(input.join("lib/index.js").exists());
}

#[test]
fn a_sandbox_kept_by_a_run_that_was_then_killed_survives_later_runs() {
    let base = TempDir::new().unwrap();
    let dead = dead_run(base.path());
    let (sandbox, input) = fill(&dead);
    let running = dead.join("pants-sandbox-running");
    fs::create_dir(&running).unwrap();
    keep_in_run_dir(&sandbox).unwrap();

    for _ in 0..2 {
        RunDir::new(base.path()).unwrap().remove();
    }

    assert!(!running.exists());
    assert!(sandbox.join("out.txt").exists());
    assert!(input.join("lib/index.js").exists());
}
