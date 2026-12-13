// SPDX-License-Identifier: GPL-2.0-or-later
// Copyright (C) The OpenTyrian Development Team
// Copyright (C) rustyrian contributors

//! Port of upstream `lvlmast.c` / `lvlmast.h`.

use serde::{Deserialize, Serialize};

pub const EVENT_MAXIMUM: usize = 2500;

pub const WEAP_END1: usize = 818;
pub const WEAP_START2: usize = 1000;
pub const WEAP_NUM: usize = 1818;
pub const PORT_NUM: usize = 60;
pub const ARMOR_NUM: usize = 4;
pub const POWER_NUM: usize = 6;
pub const ENGINE_NUM: usize = 6;
pub const OPTION_NUM: usize = 37;
pub const SHIP_NUM: usize = 18;
pub const SHIELD_NUM: usize = 11;
pub const SPECIAL_NUM: usize = 54;

pub const ENEMY_END1: usize = 850;
pub const ENEMY_START2: usize = 1001;
pub const ENEMY_NUM: usize = 1850;

/// `shapeFile` `[1..36]`.
pub const SHAPE_FILE: [u8; 36] = *b"2478ABCDEFGHIJKLMNOPQRSTU5#V0@3^59'%";

/// `lvlmast.c` has no mutable globals.
#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
pub struct State {}
