//! `cargo xtask fetch-data`: the freeware Tyrian 2000 data, verified by hash.
//! It is downloaded, never redistributed: the archive carries no license text
//! (its readme says "All Rights Reserved"), while camanis.net lists it under
//! the 2004 freeware release.

use crate::tools::{run_status, sha256_hex};
use anyhow::{Context, Result, bail};
use std::io::Read;
use std::path::Path;
use std::process::Command;

const URL: &str = "https://www.camanis.net/tyrian/tyrian2000.zip";
const SHA256: &str = "348bc76e73514e452279b8730cf217daf0f70a282f07b6b94af653d87e921667";
/// Only in the Tyrian 2000 data: tells it apart from a stale 2.1 `data/`.
const PROBE: &str = "tyrian5.lvl";

pub fn run(root: &Path) -> Result<()> {
    let data = root.join("data");
    let stamp = data.join(".sha256");
    if std::fs::read_to_string(&stamp).is_ok_and(|s| s.trim() == SHA256)
        && data.join(PROBE).is_file()
    {
        eprintln!("data/ already matches {SHA256}");
        return Ok(());
    }

    let tmp = root.join("target/xtask");
    std::fs::create_dir_all(&tmp)?;
    let zip_path = tmp.join("tyrian2000.zip");
    run_status(
        Command::new("curl")
            .args(["-fsSL", "--retry", "3", "-o"])
            .arg(&zip_path)
            .arg(URL),
    )?;
    let bytes = std::fs::read(&zip_path)?;
    let got = sha256_hex(&bytes);
    if got != SHA256 {
        bail!("tyrian2000.zip SHA-256 mismatch: expected {SHA256}, got {got}");
    }

    std::fs::create_dir_all(&data)?;
    let mut archive = zip::ZipArchive::new(std::io::Cursor::new(bytes))?;
    let mut count = 0usize;
    for i in 0..archive.len() {
        let mut entry = archive.by_index(i)?;
        if entry.is_dir() {
            continue;
        }
        let raw_name = entry.name()?.into_owned();
        let name = Path::new(&raw_name)
            .file_name()
            .context("zip entry without file name")?
            .to_string_lossy()
            .to_lowercase();
        let mut buf = Vec::with_capacity(usize::try_from(entry.size())?);
        entry.read_to_end(&mut buf)?;
        std::fs::write(data.join(&name), buf).with_context(|| format!("writing data/{name}"))?;
        count += 1;
    }
    if !data.join(PROBE).is_file() {
        bail!("tyrian2000.zip did not contain {PROBE}");
    }
    std::fs::write(&stamp, format!("{SHA256}\n"))?;
    eprintln!("extracted {count} files into data/");
    Ok(())
}
