// Copyright 2025 Pants project contributors (see CONTRIBUTORS.md).
// Licensed under the Apache License, Version 2.0 (see LICENSE).

use ::fs::DirectoryDigest;
use std::fs;
use std::io::Write;
use std::os::unix::fs::PermissionsExt;
use std::path::PathBuf;
use tempfile::TempDir;

use crate::test_util::prep_store;
use crate::{Sandboxer, SandboxerClient, SandboxerService, ensure_socket_file_removed};

#[test]
fn test_ensure_socket_file_removed() {
    let dir = TempDir::new().unwrap();
    let subdir = dir.path().join("subdir");
    fs::create_dir(&subdir).unwrap();
    let socket_path = subdir.join("socket");

    // No-op if the socket_path doesn't exist.
    assert!(!fs::exists(&socket_path).unwrap());
    assert_eq!(Ok(()), ensure_socket_file_removed(&socket_path));
    assert!(!fs::exists(&socket_path).unwrap());

    // Fail if it exists but can't be deleted (because we lack write perms on the enclosing dir).
    let mut file = fs::File::create(&socket_path).unwrap();
    file.write(b"SOME CONTENT").unwrap();
    file.flush().unwrap();
    assert!(fs::exists(&socket_path).unwrap());
    fs::set_permissions(&subdir, fs::Permissions::from_mode(0o644)).unwrap();
    assert_eq!(
        Err("Permission denied (os error 13)".to_string()),
        ensure_socket_file_removed(&socket_path)
    );
    fs::set_permissions(&subdir, fs::Permissions::from_mode(0o755)).unwrap();

    // Succeed in deleting otherwise.
    assert!(fs::exists(&socket_path).unwrap());
    assert_eq!(Ok(()), ensure_socket_file_removed(&socket_path));
    assert!(!fs::exists(&socket_path).unwrap());
}

#[tokio::test]
async fn test_sandboxer_service() {
    // Tests the GRPC client and server by running all in-process,
    // without the process management wrapping.
    let dir = TempDir::new().unwrap();
    let dir_path = dir.path();
    let (store_cli_opt, dir_digest) = prep_store(dir_path).await;
    let socket_path = dir_path.join("sandboxer.sock");
    let sandbox_path = dir_path.join("sandbox");

    let mut sandboxer_service = SandboxerService::new(socket_path.clone(), store_cli_opt, None);
    tokio::spawn(async move { sandboxer_service.serve().await.unwrap() });

    let mut client = SandboxerClient::connect_with_retries(&socket_path)
        .await
        .unwrap();
    let res = client
        .materialize_directory(
            &sandbox_path,
            &sandbox_path,
            &DirectoryDigest::from_persisted_digest(dir_digest.as_digest()),
            &[],
        )
        .await;
    assert_eq!(Ok(()), res);

    let materialized_content =
        fs::read_to_string(sandbox_path.join("subdir").join("greeting.txt")).unwrap();
    assert_eq!("Hello, world!", materialized_content);
}

#[tokio::test]
async fn test_sandboxer_writes_a_read_only_directory_when_asked() {
    // An immutable input (a tool's installed package store) is written by the sandboxer, read-only, so
    // its files never pass through the Pants process; a sandbox stays writable.
    let dir = TempDir::new().unwrap();
    let dir_path = dir.path();
    let (store_cli_opt, dir_digest) = prep_store(dir_path).await;
    let socket_path = dir_path.join("sandboxer.sock");

    let mut sandboxer_service = SandboxerService::new(socket_path.clone(), store_cli_opt, None);
    tokio::spawn(async move { sandboxer_service.serve().await.unwrap() });
    let mut client = SandboxerClient::connect_with_retries(&socket_path)
        .await
        .unwrap();

    let digest = DirectoryDigest::from_persisted_digest(dir_digest.as_digest());
    let immutable = dir_path.join("immutable");
    let sandbox = dir_path.join("sandbox");
    assert_eq!(
        Ok(()),
        client
            .materialize_read_only_directory(&immutable, dir_path, &digest)
            .await
    );
    assert_eq!(
        Ok(()),
        client
            .materialize_directory(&sandbox, dir_path, &digest, &[])
            .await
    );
    for (root, read_only) in [(immutable, true), (sandbox, false)] {
        let file = root.join("subdir").join("greeting.txt");
        assert_eq!("Hello, world!", fs::read_to_string(&file).unwrap());
        let writable = fs::metadata(&file).unwrap().permissions().mode() & 0o222 != 0;
        assert_eq!(!read_only, writable, "{root:?}: writable={writable}");
    }
}

#[tokio::test]
async fn test_each_sandboxer_of_one_process_has_its_own_socket() {
    // pantsd builds a new scheduler, and so a new Sandboxer, when its options change, in the same process: the old
    // Sandboxer's server runs until it is dropped, so the two must never share a socket path, or the new one's client
    // reaches the old server and loses it mid-request ("transport error").
    let dir = TempDir::new().unwrap();
    let (store_cli_opt, _dir_digest) = prep_store(dir.path()).await;
    let workdir = dir.path().join("workdir");
    let first = Sandboxer::new(
        PathBuf::from("sandboxer"),
        workdir.clone(),
        store_cli_opt.clone(),
    )
    .await
    .unwrap();
    let second = Sandboxer::new(PathBuf::from("sandboxer"), workdir, store_cli_opt)
        .await
        .unwrap();
    assert_ne!(first.socket_path(), second.socket_path());
}

#[test]
fn test_the_sandboxer_runtime_bounds_its_blocking_threads() {
    // Materializing pnpm's store runs one blocking file operation per file (44,699 of them): the runtime must not
    // grow a thread, and a stack, per file in flight.
    use std::sync::Arc;
    use std::sync::atomic::{AtomicUsize, Ordering};

    let workers = 2;
    let running = Arc::new(AtomicUsize::new(0));
    let most = Arc::new(AtomicUsize::new(0));
    crate::runtime(workers).unwrap().block_on(async {
        let operations: Vec<_> = (0..64)
            .map(|_| {
                let (running, most) = (running.clone(), most.clone());
                tokio::task::spawn_blocking(move || {
                    let now = running.fetch_add(1, Ordering::SeqCst) + 1;
                    most.fetch_max(now, Ordering::SeqCst);
                    std::thread::sleep(std::time::Duration::from_millis(50));
                    running.fetch_sub(1, Ordering::SeqCst);
                })
            })
            .collect();
        for operation in operations {
            operation.await.unwrap();
        }
    });
    let most = most.load(Ordering::SeqCst);
    assert!(most >= 1);
    assert!(
        most <= crate::max_blocking_threads(workers),
        "{most} blocking operations ran at once beside {workers} workers"
    );
}
