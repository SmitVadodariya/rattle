// SPDX-License-Identifier: Apache-2.0
//! Test-only process peer. It does not implement Agda or substitute for a translator fixture oracle.
use std::fs::{self, OpenOptions};
use std::io::{self, BufRead, Write};
use std::process;

fn main() {
    assert!(std::env::args().any(|s| s == "--interaction-json"), "protocol option missing");
    let dir = std::env::current_exe().unwrap().parent().unwrap().to_owned();
    let rules = fs::read_to_string(dir.join("rules.txt")).unwrap();
    let mut starts = OpenOptions::new().create(true).append(true).open(dir.join("starts")).unwrap();
    writeln!(starts, "started").unwrap();
    let (mut out, mut err) = (io::stdout().lock(), io::stderr().lock());
    for request in io::stdin().lock().lines() {
        let request = request.unwrap();
        let mut applies = false;
        for line in rules.lines() {
            if let Some(rule) = line.strip_prefix('?') {
                applies = if rule == "any" { true }
                    else if let Some(s) = rule.strip_prefix("contains ") { request.contains(s) }
                    else if let Some(s) = rule.strip_prefix("suffix ") { request.ends_with(s) }
                    else { panic!("unknown test rule") };
            } else if applies {
                if let Some(s) = line.strip_prefix('+') { writeln!(out, "{s}").unwrap(); }
                else if let Some(s) = line.strip_prefix('!') { writeln!(err, "{s}").unwrap(); }
                else if let Some(s) = line.strip_prefix('#') {
                    out.flush().unwrap(); err.flush().unwrap(); process::exit(s.parse().unwrap());
                } else if !line.is_empty() { panic!("unknown test response"); }
            }
        }
        out.flush().unwrap();
        err.flush().unwrap();
    }
}
