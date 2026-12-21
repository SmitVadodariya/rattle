// Copyright 2026 Anthropic PBC
// SPDX-License-Identifier: Apache-2.0

//! A kernel for finished terms, which answers yes or no.
#![deny(unsafe_code)]

#[cfg(panic = "abort")]
compile_error!("a limit unwinds to the door: antt-judge needs panic = \"unwind\"");

#[cfg(antt_lower_at_once)]
mod audit;
mod bind;
mod check;
mod close;
mod code;
mod cof;
mod conv;
mod cube;
mod data;
mod door;
mod eval;
mod force;
mod globals;
mod hash;
mod heap_placement;
mod heap_tables;
mod held;
mod kan;
mod level;
mod limit;
mod load;
mod machine;
mod native;
#[allow(unsafe_code)]
mod raw;
mod reads;
mod room_bounds;
mod run;
mod shape;
mod subst;
mod term;
mod text;
mod value;
#[cfg(all(target_os = "windows", target_arch = "x86_64", target_env = "msvc", feature = "win-budget-preflight"))]
#[allow(unsafe_code)]
mod windows_budget;
#[cfg(all(target_os = "windows", target_arch = "x86_64", target_env = "msvc", feature = "win-budget-preflight"))]
#[allow(unsafe_code, dead_code)]
mod windows_span;

pub use door::{Door, Kernel};
pub use native::operations;
