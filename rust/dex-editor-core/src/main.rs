use std::io::{self, Read};
use std::path::PathBuf;

use anyhow::Result;
use clap::{Args, Parser, Subcommand, ValueEnum};
use dex_editor_core::{InspectRequest, SaveRequest, WorkspaceKind, inspect, save};

#[derive(Parser)]
#[command(name = "dex-editor-core")]
struct Cli {
    #[command(subcommand)]
    command: Command,
}

#[derive(Subcommand)]
enum Command {
    Inspect(InspectArgs),
    Save(SaveArgs),
}

#[derive(Clone, Copy, Debug, ValueEnum)]
enum WorkspaceKindArg {
    Seed,
    Packet,
    Decision,
}

impl From<WorkspaceKindArg> for WorkspaceKind {
    fn from(value: WorkspaceKindArg) -> Self {
        match value {
            WorkspaceKindArg::Seed => WorkspaceKind::Seed,
            WorkspaceKindArg::Packet => WorkspaceKind::Packet,
            WorkspaceKindArg::Decision => WorkspaceKind::Decision,
        }
    }
}

#[derive(Args)]
struct InspectArgs {
    #[arg(long)]
    repo_root: PathBuf,
    #[arg(long)]
    path: String,
    #[arg(long, value_enum)]
    workspace_kind: WorkspaceKindArg,
    #[arg(long = "write-target")]
    write_targets: Vec<String>,
    #[arg(long, default_value_t = 256 * 1024)]
    max_preview_bytes: usize,
}

#[derive(Args)]
struct SaveArgs {
    #[arg(long)]
    repo_root: PathBuf,
    #[arg(long)]
    path: String,
    #[arg(long = "write-target")]
    write_targets: Vec<String>,
    #[arg(long)]
    expected_modified_time_ns: Option<u128>,
    #[arg(long, default_value_t = false)]
    allow_create: bool,
}

fn main() {
    if let Err(error) = run() {
        eprintln!("{error}");
        std::process::exit(1);
    }
}

fn run() -> Result<()> {
    let cli = Cli::parse();
    match cli.command {
        Command::Inspect(args) => {
            let result = inspect(&InspectRequest {
                repo_root: args.repo_root,
                path: args.path,
                workspace_kind: args.workspace_kind.into(),
                write_targets: args.write_targets,
                max_preview_bytes: args.max_preview_bytes,
            })?;
            println!("{}", serde_json::to_string(&result)?);
        }
        Command::Save(args) => {
            let mut content = String::new();
            io::stdin().read_to_string(&mut content)?;
            let result = save(&SaveRequest {
                repo_root: args.repo_root,
                path: args.path,
                write_targets: args.write_targets,
                expected_modified_time_ns: args.expected_modified_time_ns,
                allow_create: args.allow_create,
                content,
            })?;
            println!("{}", serde_json::to_string(&result)?);
        }
    }
    Ok(())
}
