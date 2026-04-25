use std::collections::HashSet;
use std::fs;
use std::path::{Component, Path, PathBuf};
use std::time::UNIX_EPOCH;

use anyhow::{Context, Result, anyhow, bail};
use serde::Serialize;

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum WorkspaceKind {
    Seed,
    Packet,
    Decision,
}

#[derive(Debug)]
pub struct InspectRequest {
    pub repo_root: PathBuf,
    pub path: String,
    pub workspace_kind: WorkspaceKind,
    pub write_targets: Vec<String>,
    pub max_preview_bytes: usize,
}

#[derive(Debug)]
pub struct SaveRequest {
    pub repo_root: PathBuf,
    pub path: String,
    pub write_targets: Vec<String>,
    pub expected_modified_time_ns: Option<u128>,
    pub allow_create: bool,
    pub content: String,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct InspectResult {
    pub relative_path: String,
    pub title: String,
    pub content: String,
    pub size_bytes: Option<u64>,
    pub exists_on_disk: bool,
    pub is_binary: bool,
    pub is_truncated: bool,
    pub modified_time_ns: Option<u128>,
    pub can_edit: bool,
    pub edit_reason: String,
    pub is_new_target: bool,
    pub message: String,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct SaveResult {
    pub relative_path: String,
    pub created: bool,
    pub size_bytes: u64,
    pub modified_time_ns: Option<u128>,
    pub message: String,
}

#[derive(Debug)]
struct ResolvedPath {
    absolute_path: PathBuf,
    relative_path: String,
    exists_on_disk: bool,
    is_file: bool,
}

pub fn inspect(request: &InspectRequest) -> Result<InspectResult> {
    let repo_root = canonical_repo_root(&request.repo_root)?;
    let target = resolve_under_repo(&repo_root, &request.path)?;
    let write_targets = normalize_write_targets(&repo_root, &request.write_targets)?;
    let mut can_edit = can_edit_path(
        request.workspace_kind,
        &target.relative_path,
        &write_targets,
    );
    let mut edit_reason = edit_reason(
        request.workspace_kind,
        can_edit,
        &target.relative_path,
    );
    let is_new_target = can_edit && !target.exists_on_disk;

    if target.exists_on_disk && !target.is_file {
        bail!("Repo artifact is not a file: {}", target.relative_path);
    }

    if !target.exists_on_disk {
        return Ok(InspectResult {
            relative_path: target.relative_path.clone(),
            title: file_name_or_path(&target.relative_path),
            content: String::new(),
            size_bytes: None,
            exists_on_disk: false,
            is_binary: false,
            is_truncated: false,
            modified_time_ns: None,
            can_edit,
            edit_reason,
            is_new_target,
            message: if is_new_target {
                "New write-scope target will be created on save.".to_string()
            } else {
                "Artifact does not exist on disk.".to_string()
            },
        });
    }

    let metadata = fs::metadata(&target.absolute_path)
        .with_context(|| format!("Failed to stat {}", target.relative_path))?;
    let size_bytes = metadata.len();
    let modified_time_ns = modified_time_ns(&target.absolute_path)?;
    let raw = fs::read(&target.absolute_path)
        .with_context(|| format!("Failed to read {}", target.relative_path))?;

    if raw.contains(&0) {
        can_edit = false;
        edit_reason = "Binary files are read-only in-app.".to_string();
        return Ok(InspectResult {
            relative_path: target.relative_path.clone(),
            title: file_name_or_path(&target.relative_path),
            content: String::new(),
            size_bytes: Some(size_bytes),
            exists_on_disk: true,
            is_binary: true,
            is_truncated: false,
            modified_time_ns,
            can_edit,
            edit_reason,
            is_new_target: false,
            message: format!("Binary file preview not available ({} bytes).", size_bytes),
        });
    }

    let truncated = raw.len() > request.max_preview_bytes;
    let preview_len = raw.len().min(request.max_preview_bytes);
    let mut content = String::from_utf8_lossy(&raw[..preview_len]).into_owned();
    if truncated {
        can_edit = false;
        edit_reason = "Truncated previews are read-only in-app.".to_string();
        content.push_str(&format!(
            "\n\n[truncated to {} of {} bytes]",
            preview_len, size_bytes
        ));
    }

    Ok(InspectResult {
        relative_path: target.relative_path.clone(),
        title: file_name_or_path(&target.relative_path),
        content,
        size_bytes: Some(size_bytes),
        exists_on_disk: true,
        is_binary: false,
        is_truncated: truncated,
        modified_time_ns,
        can_edit,
        edit_reason,
        is_new_target: false,
        message: if truncated {
            format!("Preview truncated at {} bytes.", preview_len)
        } else {
            "Preview ready.".to_string()
        },
    })
}

pub fn save(request: &SaveRequest) -> Result<SaveResult> {
    let repo_root = canonical_repo_root(&request.repo_root)?;
    let target = resolve_under_repo(&repo_root, &request.path)?;
    let write_targets = normalize_write_targets(&repo_root, &request.write_targets)?;

    if !write_targets.contains(&target.relative_path) {
        bail!(
            "Artifact is outside the current write scope: {}",
            target.relative_path
        );
    }
    if target.exists_on_disk && !target.is_file {
        bail!("Repo artifact is not a file: {}", target.relative_path);
    }
    if !target.exists_on_disk && !request.allow_create {
        bail!("Repo artifact not found: {}", target.relative_path);
    }

    if target.exists_on_disk {
        let current_modified_time = modified_time_ns(&target.absolute_path)?;
        if let Some(expected_modified_time_ns) = request.expected_modified_time_ns {
            if Some(expected_modified_time_ns) != current_modified_time {
                bail!(
                    "Save conflict: {} changed on disk.",
                    target.relative_path
                );
            }
        }
    }

    if let Some(parent) = target.absolute_path.parent() {
        fs::create_dir_all(parent)
            .with_context(|| format!("Failed to create parent directory for {}", target.relative_path))?;
    }
    fs::write(&target.absolute_path, request.content.as_bytes())
        .with_context(|| format!("Failed to write {}", target.relative_path))?;

    let metadata = fs::metadata(&target.absolute_path)
        .with_context(|| format!("Failed to stat {}", target.relative_path))?;
    let size_bytes = metadata.len();
    let created = !target.exists_on_disk;
    Ok(SaveResult {
        relative_path: target.relative_path,
        created,
        size_bytes,
        modified_time_ns: modified_time_ns(&target.absolute_path)?,
        message: if created {
            "Created and saved file.".to_string()
        } else {
            "Saved file.".to_string()
        },
    })
}

fn can_edit_path(
    workspace_kind: WorkspaceKind,
    relative_path: &str,
    write_targets: &HashSet<String>,
) -> bool {
    if workspace_kind == WorkspaceKind::Decision {
        return false;
    }
    write_targets.contains(relative_path)
}

fn edit_reason(
    workspace_kind: WorkspaceKind,
    can_edit: bool,
    relative_path: &str,
) -> String {
    if can_edit {
        String::new()
    } else if workspace_kind == WorkspaceKind::Decision {
        "Decision workspaces are read-only.".to_string()
    } else {
        format!(
            "This artifact is outside the current write scope: {}",
            relative_path
        )
    }
}

fn normalize_write_targets(repo_root: &Path, write_targets: &[String]) -> Result<HashSet<String>> {
    let mut normalized = HashSet::new();
    for target in write_targets {
        let resolved = resolve_under_repo(repo_root, target)?;
        normalized.insert(resolved.relative_path);
    }
    Ok(normalized)
}

fn canonical_repo_root(repo_root: &Path) -> Result<PathBuf> {
    let normalized = normalize_path(repo_root);
    if !normalized.exists() {
        bail!("Repo root not found: {}", normalized.display());
    }
    fs::canonicalize(&normalized).context("Failed to canonicalize repo root")
}

fn resolve_under_repo(repo_root: &Path, raw: &str) -> Result<ResolvedPath> {
    let raw_path = Path::new(raw);
    let joined = if raw_path.is_absolute() {
        raw_path.to_path_buf()
    } else {
        repo_root.join(raw_path)
    };
    let normalized = normalize_path(&joined);
    let comparable = if normalized.exists() {
        fs::canonicalize(&normalized)
            .with_context(|| format!("Failed to canonicalize {}", normalized.display()))?
    } else {
        normalized.clone()
    };
    if !comparable.starts_with(repo_root) {
        bail!("Repo artifact path escapes repo root: {}", raw);
    }
    let relative_path = comparable
        .strip_prefix(repo_root)
        .map_err(|_| anyhow!("Repo artifact path escapes repo root: {}", raw))?
        .to_string_lossy()
        .replace('\\', "/");
    Ok(ResolvedPath {
        absolute_path: comparable.clone(),
        relative_path,
        exists_on_disk: comparable.exists(),
        is_file: comparable.is_file(),
    })
}

fn normalize_path(path: &Path) -> PathBuf {
    let mut normalized = PathBuf::new();
    for component in path.components() {
        match component {
            Component::Prefix(prefix) => normalized.push(prefix.as_os_str()),
            Component::RootDir => normalized.push(component.as_os_str()),
            Component::CurDir => {}
            Component::ParentDir => {
                normalized.pop();
            }
            Component::Normal(segment) => normalized.push(segment),
        }
    }
    normalized
}

fn modified_time_ns(path: &Path) -> Result<Option<u128>> {
    let modified = fs::metadata(path)
        .with_context(|| format!("Failed to stat {}", path.display()))?
        .modified()
        .with_context(|| format!("Failed to read modified time for {}", path.display()))?;
    let duration = modified
        .duration_since(UNIX_EPOCH)
        .map_err(|_| anyhow!("Modified time predates UNIX epoch for {}", path.display()))?;
    Ok(Some(duration.as_nanos()))
}

fn file_name_or_path(relative_path: &str) -> String {
    Path::new(relative_path)
        .file_name()
        .and_then(|name| name.to_str())
        .map(ToOwned::to_owned)
        .unwrap_or_else(|| relative_path.to_string())
}

#[cfg(test)]
mod tests {
    use super::*;
    use tempfile::TempDir;

    fn temp_repo() -> TempDir {
        tempfile::tempdir().expect("temp repo")
    }

    #[test]
    fn rejects_path_escape() {
        let repo = temp_repo();
        let error = inspect(&InspectRequest {
            repo_root: repo.path().to_path_buf(),
            path: "../secret.txt".to_string(),
            workspace_kind: WorkspaceKind::Packet,
            write_targets: vec![],
            max_preview_bytes: 256,
        })
        .expect_err("expected escape failure");
        assert!(error.to_string().contains("escapes repo root"));
    }

    #[test]
    fn inspect_returns_read_only_for_non_write_scope_files() {
        let repo = temp_repo();
        let file = repo.path().join("docs/readme.md");
        fs::create_dir_all(file.parent().unwrap()).unwrap();
        fs::write(&file, "hello").unwrap();

        let result = inspect(&InspectRequest {
            repo_root: repo.path().to_path_buf(),
            path: "docs/readme.md".to_string(),
            workspace_kind: WorkspaceKind::Packet,
            write_targets: vec![],
            max_preview_bytes: 256,
        })
        .unwrap();

        assert!(result.exists_on_disk);
        assert!(!result.can_edit);
        assert!(result.edit_reason.contains("outside the current write scope"));
    }

    #[test]
    fn inspect_allows_missing_in_scope_targets() {
        let repo = temp_repo();
        let result = inspect(&InspectRequest {
            repo_root: repo.path().to_path_buf(),
            path: "docs/new-note.md".to_string(),
            workspace_kind: WorkspaceKind::Packet,
            write_targets: vec!["docs/new-note.md".to_string()],
            max_preview_bytes: 256,
        })
        .unwrap();

        assert!(!result.exists_on_disk);
        assert!(result.can_edit);
        assert!(result.is_new_target);
    }

    #[test]
    fn inspect_handles_binary_and_oversized_files() {
        let repo = temp_repo();
        let binary = repo.path().join("assets/logo.bin");
        let large = repo.path().join("logs/big.txt");
        fs::create_dir_all(binary.parent().unwrap()).unwrap();
        fs::create_dir_all(large.parent().unwrap()).unwrap();
        fs::write(&binary, b"\0\x01\x02binary").unwrap();
        fs::write(&large, "A".repeat(1024)).unwrap();

        let binary_result = inspect(&InspectRequest {
            repo_root: repo.path().to_path_buf(),
            path: "assets/logo.bin".to_string(),
            workspace_kind: WorkspaceKind::Packet,
            write_targets: vec!["assets/logo.bin".to_string()],
            max_preview_bytes: 128,
        })
        .unwrap();
        assert!(binary_result.is_binary);
        assert!(!binary_result.can_edit);
        assert_eq!(binary_result.edit_reason, "Binary files are read-only in-app.");

        let large_result = inspect(&InspectRequest {
            repo_root: repo.path().to_path_buf(),
            path: "logs/big.txt".to_string(),
            workspace_kind: WorkspaceKind::Packet,
            write_targets: vec!["logs/big.txt".to_string()],
            max_preview_bytes: 128,
        })
        .unwrap();
        assert!(large_result.is_truncated);
        assert!(!large_result.can_edit);
        assert_eq!(large_result.edit_reason, "Truncated previews are read-only in-app.");
        assert!(large_result.content.contains("[truncated to 128 of 1024 bytes]"));
    }

    #[test]
    fn save_succeeds_for_lawful_paths() {
        let repo = temp_repo();
        let path = repo.path().join("docs/note.md");
        fs::create_dir_all(path.parent().unwrap()).unwrap();
        fs::write(&path, "hello").unwrap();

        let result = save(&SaveRequest {
            repo_root: repo.path().to_path_buf(),
            path: "docs/note.md".to_string(),
            write_targets: vec!["docs/note.md".to_string()],
            expected_modified_time_ns: modified_time_ns(&path).unwrap(),
            allow_create: false,
            content: "updated".to_string(),
        })
        .unwrap();

        assert!(!result.created);
        assert_eq!(fs::read_to_string(&path).unwrap(), "updated");
    }

    #[test]
    fn save_rejects_non_writable_paths() {
        let repo = temp_repo();
        let path = repo.path().join("docs/note.md");
        fs::create_dir_all(path.parent().unwrap()).unwrap();
        fs::write(&path, "hello").unwrap();

        let error = save(&SaveRequest {
            repo_root: repo.path().to_path_buf(),
            path: "docs/note.md".to_string(),
            write_targets: vec![],
            expected_modified_time_ns: None,
            allow_create: false,
            content: "updated".to_string(),
        })
        .expect_err("expected non-writable failure");

        assert!(error.to_string().contains("outside the current write scope"));
    }

    #[test]
    fn save_rejects_stale_modified_times() {
        let repo = temp_repo();
        let path = repo.path().join("docs/note.md");
        fs::create_dir_all(path.parent().unwrap()).unwrap();
        fs::write(&path, "hello").unwrap();
        let stale = modified_time_ns(&path).unwrap().unwrap();
        fs::write(&path, "external change").unwrap();

        let error = save(&SaveRequest {
            repo_root: repo.path().to_path_buf(),
            path: "docs/note.md".to_string(),
            write_targets: vec!["docs/note.md".to_string()],
            expected_modified_time_ns: Some(stale),
            allow_create: false,
            content: "updated".to_string(),
        })
        .expect_err("expected stale write failure");

        assert!(error.to_string().contains("Save conflict"));
    }
}
