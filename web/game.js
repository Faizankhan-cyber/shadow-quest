/* SHADOW QUEST — Browser-Playable HTML5 Canvas Edition
 * Shares the exact pixel-art sprite sheets, world tiles, parallax backgrounds,
 * and synthesized WAV audio generated in shadow_quest/assets/.
 */
(() => {
  "use strict";

  const W = 1280, H = 720, TS = 48;
  const GRAVITY = 1580, MAX_FALL = 920;
  const WALK_SPD = 240, RUN_SPD = 350, ACCEL = 2200, FRIC = 2000;
  const JUMP_V = -620, DJUMP_V = -560;
  const SAVE_KEY = "shadow_quest_save_v1";

  const WORLDS = [
    {
      id: 1, key: "forest", name: "Enchanted Forest", subtitle: "Grove of the Ancient Roots",
      bossName: "Forest Guardian", accent: "#4ed87c", skyTop: "#081210", skyBot: "#122a22",
      fog: "rgba(38,92,66,0.28)", desc: "Giant ancient trees, glowing mushrooms, hanging vines, and cursed ruins."
    },
    {
      id: 2, key: "castle", name: "Forgotten Castle", subtitle: "Halls of the Broken Crown",
      bossName: "Cursed Knight", accent: "#d6565c", skyTop: "#0c0e1a", skyBot: "#1e2034",
      fog: "rgba(56,62,88,0.28)", desc: "Moonlit gothic battlements, flickering torches, rusted chains, and stone towers."
    },
    {
      id: 3, key: "caverns", name: "Crystal Caverns", subtitle: "Abyss of Resonance",
      bossName: "Crystal Beast", accent: "#ac66ff", skyTop: "#0a0a1c", skyBot: "#20123c",
      fog: "rgba(86,52,148,0.28)", desc: "Subterranean lakes, luminous purple crystals, and echoing arcane shafts."
    },
    {
      id: 4, key: "fortress", name: "Shadow Fortress", subtitle: "Citadel of the Eclipse",
      bossName: "Shadow Lord", accent: "#f44444", skyTop: "#18060c", skyBot: "#400e16",
      fog: "rgba(126,26,36,0.28)", desc: "Crimson storm skies, molten lava chasms, floating bastions, and dark energy."
    },
  ];

  const ENEMY_ROWS = {
    root_stalker: 0, forest_wisp: 1, skeleton_guard: 2, gargoyle: 3,
    crystal_golem: 4, shard_bat: 5, shadow_wraith: 6, hell_knight: 7,
  };
  const ENEMY_SPECS = {
    root_stalker: { hp: 58, spd: 95, dmg: 14, fly: false, col: "#56e080" },
    forest_wisp: { hp: 42, spd: 105, dmg: 12, fly: true, col: "#60f592" },
    skeleton_guard: { hp: 76, spd: 115, dmg: 17, fly: false, col: "#dc4854" },
    gargoyle: { hp: 60, spd: 135, dmg: 15, fly: true, col: "#d63e4e" },
    crystal_golem: { hp: 105, spd: 85, dmg: 20, fly: false, col: "#b066ff" },
    shard_bat: { hp: 64, spd: 150, dmg: 16, fly: true, col: "#84c6ff" },
    hell_knight: { hp: 124, spd: 125, dmg: 22, fly: false, col: "#ff5434" },
    shadow_wraith: { hp: 84, spd: 145, dmg: 19, fly: true, col: "#ec3044" },
  };
  const BOSS_SPECS = {
    forest: { name: "Forest Guardian", hp: 260, dmg: 18, spd: 95, col: "#58f28a", bw: 84, bh: 118 },
    castle: { name: "Cursed Knight", hp: 350, dmg: 22, spd: 135, col: "#ec3e4e", bw: 82, bh: 120 },
    caverns: { name: "Crystal Beast", hp: 440, dmg: 24, spd: 140, col: "#b66aff", bw: 92, bh: 118 },
    fortress: { name: "Shadow Lord", hp: 650, dmg: 28, spd: 175, col: "#ff3a48", bw: 102, bh: 140 },
  };
  const PLAYER_ROWS = {
    idle: [0, 4, 5.5], walk: [1, 6, 9.5], run: [2, 6, 13.5], jump: [3, 3, 10],
    fall: [4, 3, 10], attack: [5, 5, 19], hurt: [6, 3, 12], death: [7, 6, 8],
  };

  const canvas = document.getElementById("game");
  const ctx = canvas.getContext("2d");
  ctx.imageSmoothingEnabled = false;
  const loadingEl = document.getElementById("loading");

  // Save System (localStorage)
  function loadSave() {
    const def = {
      unlocked: 1, completed: [], totalCoins: 0, bestCoins: { 1: 0, 2: 0, 3: 0, 4: 0 },
      sfx: 0.7, shake: true, showControls: true,
    };
    try {
      const raw = JSON.parse(localStorage.getItem(SAVE_KEY) || "null");
      if (raw) return { ...def, ...raw, bestCoins: { ...def.bestCoins, ...(raw.bestCoins || {}) } };
    } catch (_) {}
    return def;
  }
  let save = loadSave();
  function persistSave() {
    try { localStorage.setItem(SAVE_KEY, JSON.stringify(save)); } catch (_) {}
  }

  // Assets
  const imgs = {};
  const sfxMap = {};
  const ASSET_BASE = "shadow_quest/assets/";
  const IMG_LIST = [
    ["player", "sprites/player_sheet.png"],
    ["enemies", "sprites/enemies_sheet.png"],
    ["collectibles", "sprites/collectibles_sheet.png"],
    ["boss_forest", "sprites/boss_forest.png"],
    ["boss_castle", "sprites/boss_castle.png"],
    ["boss_caverns", "sprites/boss_caverns.png"],
    ["boss_fortress", "sprites/boss_fortress.png"],
    ["tiles_forest", "images/tiles_forest.png"],
    ["tiles_castle", "images/tiles_castle.png"],
    ["tiles_caverns", "images/tiles_caverns.png"],
    ["tiles_fortress", "images/tiles_fortress.png"],
    ["bg_forest_far", "backgrounds/bg_forest_far.png"],
    ["bg_forest_mid", "backgrounds/bg_forest_mid.png"],
    ["bg_castle_far", "backgrounds/bg_castle_far.png"],
    ["bg_castle_mid", "backgrounds/bg_castle_mid.png"],
    ["bg_caverns_far", "backgrounds/bg_caverns_far.png"],
    ["bg_caverns_mid", "backgrounds/bg_caverns_mid.png"],
    ["bg_fortress_far", "backgrounds/bg_fortress_far.png"],
    ["bg_fortress_mid", "backgrounds/bg_fortress_mid.png"],
  ];
  const SFX_NAMES = [
    "sword_slash", "magic_cast", "magic_hit", "hit_enemy", "player_hurt",
    "jump", "double_jump", "coin", "potion", "powerup", "boss_roar",
    "victory", "game_over", "menu_select",
  ];

  function playSfx(name) {
    if (save.sfx <= 0 || !sfxMap[name]) return;
    try {
      const a = sfxMap[name].cloneNode();
      a.volume = save.sfx;
      a.play().catch(() => {});
    } catch (_) {}
  }

  function loadAllAssets() {
    for (const n of SFX_NAMES) {
      const a = new Audio(`${ASSET_BASE}sounds/${n}.wav`);
      a.preload = "auto";
      sfxMap[n] = a;
    }
    return Promise.all(IMG_LIST.map(([key, rel]) => new Promise((res) => {
      const im = new Image();
      im.onload = () => { imgs[key] = im; res(); };
      im.onerror = () => res();
      im.src = ASSET_BASE + rel;
    })));
  }

  // Input
  const keys = new Set();
  const mouse = { x: 0, y: 0 };
  let buttons = [];

  canvas.addEventListener("mousemove", (e) => {
    const r = canvas.getBoundingClientRect();
    mouse.x = (e.clientX - r.left) * (W / r.width);
    mouse.y = (e.clientY - r.top) * (H / r.height);
  });
  canvas.addEventListener("contextmenu", (e) => e.preventDefault());
  canvas.addEventListener("mousedown", (e) => {
    if (state === "playing") {
      if (e.button === 0) triggerSword();
      else if (e.button === 2) triggerMagic();
      return;
    }
    if (e.button === 0) {
      for (const b of buttons) {
        if (b.enabled !== false && mouse.x >= b.x && mouse.x <= b.x + b.w && mouse.y >= b.y && mouse.y <= b.y + b.h) {
          handleAction(b.action);
          break;
        }
      }
    }
  });
  window.addEventListener("keydown", (e) => {
    const c = e.code;
    if (["Space", "ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight"].includes(c)) e.preventDefault();
    if (!keys.has(c)) {
      if (c === "Escape") {
        if (state === "playing") state = "paused";
        else if (state === "paused") state = "playing";
        else if (state === "level_select" || state === "settings") state = "menu";
      } else if (state === "playing") {
        if (c === "Space" || c === "KeyW" || c === "ArrowUp") player.jumpBuf = 0.12;
        else if (c === "KeyJ") triggerSword();
        else if (c === "KeyK") triggerMagic();
        else if (c === "KeyQ") usePotion();
      }
    }
    keys.add(c);
  });
  window.addEventListener("keyup", (e) => keys.delete(e.code));

  // Game State
  let state = "menu";
  let uiTime = 0;
  let currentLevelId = save.unlocked;
  let level = null, player = null, cam = null;
  let projectiles = [], particles = [], texts = [];
  let victoryDone = false;

  const rectsOverlap = (a, b) => a.x < b.x + b.w && a.x + a.w > b.x && a.y < b.y + b.h && a.y + a.h > b.y;

  function addText(x, y, text, color) {
    texts.push({ x, y, text, color, life: 0.85 });
  }
  function emitBurst(x, y, color, count = 14, spd = 180, grav = 240) {
    for (let i = 0; i < count; i++) {
      const a = Math.random() * Math.PI * 2;
      const s = spd * (0.3 + Math.random() * 0.7);
      particles.push({ x, y, vx: Math.cos(a) * s, vy: Math.sin(a) * s - 30, life: 0.25 + Math.random() * 0.3, max: 0.55, sz: 2.5 + Math.random() * 3.5, color, grav });
    }
    if (particles.length > 320) particles.splice(0, particles.length - 320);
  }
  function shake(intensity, dur = 0.22) {
    if (!save.shake || !cam) return;
    cam.shakeInt = Math.max(cam.shakeInt, intensity);
    cam.shakeT = Math.max(cam.shakeT, dur);
  }

  // Build World
  function buildLevel(id) {
    const meta = WORLDS[id - 1];
    const width = 76 * TS, height = 17 * TS, groundY = 13 * TS;
    const tiles = [], hazards = [], enemies = [], collectibles = [];
    const addGround = (cs, ce, row = 13) => {
      for (let c = cs; c <= ce; c++) for (let r = row; r <= 16; r++) tiles.push({ x: c * TS, y: r * TS, w: TS, h: TS, top: r === row });
    };
    const addPlat = (cs, ce, row) => {
      for (let c = cs; c <= ce; c++) tiles.push({ x: c * TS, y: row * TS, w: TS, h: TS, top: true });
    };
    const addWall = (col) => {
      for (let r = 0; r <= 16; r++) tiles.push({ x: col * TS, y: r * TS, w: TS, h: TS, top: r === 0 });
    };
    const addCoins = (sx, y, n) => {
      for (let i = 0; i < n; i++) {
        const ay = y - Math.sin((i / Math.max(1, n - 1)) * Math.PI) * 28;
        collectibles.push({ x: sx + i * 44, y: ay, by: ay, kind: "coin", got: false, t: i * 0.4 });
      }
    };
    const addItem = (x, y, kind) => collectibles.push({ x, y, by: y, kind, got: false, t: 0 });
    const addEnemy = (x, y, kind, span = 155) => {
      const sp = ENEMY_SPECS[kind];
      enemies.push({
        x, y, w: 40, h: 52, hx: x, hy: y, pl: x - span, pr: x + span,
        vx: sp.spd, vy: 0, facing: 1, kind, hp: sp.hp, maxHp: sp.hp,
        dmg: sp.dmg, spd: sp.spd, fly: sp.fly, col: sp.col, alive: true, t: 0, flash: 0, cd: 1.4,
      });
    };

    addWall(0); addWall(75);
    if (meta.key === "forest") {
      addGround(1, 16); addGround(19, 34); addGround(37, 51); addGround(53, 74);
      addPlat(7, 11, 10); addPlat(14, 19, 9); addPlat(23, 27, 10); addPlat(29, 33, 8);
      addPlat(39, 43, 10); addPlat(45, 49, 8); addPlat(57, 60, 10); addPlat(66, 69, 10);
      addEnemy(11 * TS, groundY - 54, "root_stalker"); addEnemy(17 * TS, 7 * TS, "forest_wisp");
      addEnemy(25 * TS, groundY - 54, "root_stalker"); addEnemy(32 * TS, 6 * TS, "forest_wisp");
      addEnemy(42 * TS, groundY - 54, "root_stalker"); addEnemy(48 * TS, 6 * TS, "forest_wisp");
      addCoins(7 * TS + 24, 9 * TS, 4); addCoins(23 * TS + 24, 9 * TS, 4); addCoins(39 * TS + 24, 9 * TS, 4);
      addItem(16 * TS + 24, 8 * TS, "magic"); addItem(31 * TS + 24, 7 * TS, "potion");
      addItem(47 * TS + 24, 7 * TS, "powerup"); addItem(54 * TS + 24, 12 * TS, "potion");
    } else if (meta.key === "castle") {
      addGround(1, 14); addGround(18, 30); addGround(34, 49); addGround(53, 74);
      addPlat(6, 10, 10); addPlat(14, 17, 11); addPlat(21, 25, 9); addPlat(28, 33, 10);
      addPlat(37, 41, 9); addPlat(44, 48, 7); addPlat(50, 52, 11); addPlat(57, 60, 10); addPlat(67, 70, 10);
      addEnemy(10 * TS, groundY - 54, "skeleton_guard"); addEnemy(18 * TS, 7 * TS, "gargoyle");
      addEnemy(24 * TS, groundY - 54, "skeleton_guard"); addEnemy(33 * TS, 6 * TS, "gargoyle");
      addEnemy(40 * TS, groundY - 54, "skeleton_guard"); addEnemy(47 * TS, 5 * TS, "gargoyle");
      addCoins(6 * TS + 24, 9 * TS, 4); addCoins(21 * TS + 24, 8 * TS, 4); addCoins(37 * TS + 24, 8 * TS, 4);
      addItem(16 * TS, 10 * TS, "magic"); addItem(30 * TS, 9 * TS, "potion");
      addItem(46 * TS, 6 * TS, "powerup"); addItem(54 * TS + 24, 12 * TS, "magic");
    } else if (meta.key === "caverns") {
      addGround(1, 13); addGround(18, 28); addGround(33, 45); addGround(53, 74);
      addPlat(6, 9, 10); addPlat(14, 17, 10); addPlat(21, 25, 9); addPlat(29, 32, 10);
      addPlat(36, 40, 8); addPlat(46, 49, 10); addPlat(50, 52, 11);
      addPlat(56, 59, 10); addPlat(63, 66, 8); addPlat(69, 72, 10);
      for (const [cs, ce] of [[14, 17], [29, 32], [46, 52]]) hazards.push({ x: cs * TS, y: 14 * TS + 10, w: (ce - cs + 1) * TS, h: 3 * TS, kind: "lake", dmg: 18 });
      addEnemy(9 * TS, groundY - 54, "crystal_golem"); addEnemy(16 * TS, 7 * TS, "shard_bat");
      addEnemy(23 * TS, groundY - 54, "crystal_golem"); addEnemy(31 * TS, 6 * TS, "shard_bat");
      addEnemy(39 * TS, groundY - 54, "crystal_golem"); addEnemy(48 * TS, 6 * TS, "shard_bat");
      addCoins(6 * TS + 24, 9 * TS, 4); addCoins(21 * TS + 24, 8 * TS, 4); addCoins(36 * TS + 24, 7 * TS, 4);
      addItem(15 * TS + 24, 9 * TS, "magic"); addItem(30 * TS + 24, 9 * TS, "potion");
      addItem(47 * TS + 24, 9 * TS, "powerup"); addItem(54 * TS + 24, 12 * TS, "potion");
    } else {
      addGround(1, 11); addGround(21, 29); addGround(39, 46); addGround(53, 74);
      addPlat(12, 15, 11); addPlat(17, 20, 9); addPlat(24, 27, 9); addPlat(30, 33, 10);
      addPlat(35, 38, 8); addPlat(41, 44, 9); addPlat(47, 50, 10);
      addPlat(56, 59, 10); addPlat(62, 65, 8); addPlat(68, 71, 10);
      for (const [cs, ce] of [[12, 20], [30, 38], [47, 52]]) hazards.push({ x: cs * TS, y: 14 * TS + 6, w: (ce - cs + 1) * TS, h: 3 * TS, kind: "lava", dmg: 28 });
      addEnemy(8 * TS, groundY - 54, "hell_knight"); addEnemy(16 * TS, 6 * TS, "shadow_wraith");
      addEnemy(24 * TS, groundY - 54, "hell_knight"); addEnemy(33 * TS, 6 * TS, "shadow_wraith");
      addEnemy(42 * TS, groundY - 54, "hell_knight"); addEnemy(49 * TS, 6 * TS, "shadow_wraith");
      addCoins(12 * TS + 20, 10 * TS, 4); addCoins(30 * TS + 20, 9 * TS, 4); addCoins(41 * TS + 20, 8 * TS, 4);
      addItem(18 * TS + 20, 8 * TS, "potion"); addItem(36 * TS + 20, 7 * TS, "magic");
      addItem(48 * TS + 20, 9 * TS, "powerup"); addItem(54 * TS + 24, 12 * TS, "potion"); addItem(55 * TS + 24, 12 * TS, "magic");
    }

    const bs = BOSS_SPECS[meta.key];
    const boss = {
      key: meta.key, name: bs.name, hp: bs.hp, maxHp: bs.hp, dmg: bs.dmg, spd: bs.spd, col: bs.col,
      x: 70 * TS, y: groundY - bs.bh, w: bs.bw, h: bs.bh, vx: 0, vy: 0, facing: -1,
      al: 54 * TS, ar: 74 * TS, gy: groundY, active: false, alive: true, phase: 1,
      flash: 0, t: 0, pose: 0, ai: "idle", aiT: 1.1, cycle: 0,
    };
    return { id, meta, width, height, groundY, tiles, hazards, enemies, collectibles, boss, triggerX: 56 * TS, t: 0 };
  }

  function startLevel(id) {
    currentLevelId = Math.max(1, Math.min(4, id));
    level = buildLevel(currentLevelId);
    player = {
      x: 120, y: level.groundY - 72, w: 32, h: 62, vx: 0, vy: 0, facing: 1,
      onGround: false, coyote: 0, jumpBuf: 0, jumps: 0, running: false,
      hp: 100, maxHp: 100, mp: 100, maxMp: 100, coins: 0, potions: 2, powerT: 0,
      atkT: 0, atkCd: 0, hitIds: new Set(), magCd: 0, invuln: 0, hurtT: 0,
      alive: true, deadDone: false, anim: "idle", animT: 0,
    };
    cam = { x: 0, y: Math.max(0, level.height - H), shakeT: 0, shakeInt: 0, ox: 0, oy: 0 };
    projectiles = []; particles = []; texts = []; victoryDone = false;
    state = "playing";
  }

  function triggerSword() {
    if (!player || !player.alive || player.atkCd > 0) return;
    player.atkT = 0.27; player.atkCd = 0.32; player.hitIds.clear(); player.animT = 0;
    playSfx("sword_slash");
  }
  function triggerMagic() {
    if (!player || !player.alive || player.magCd > 0 || player.mp < 25) return;
    player.mp -= 25; player.magCd = 0.45;
    const dmg = Math.round(32 * (player.powerT > 0 ? 1.55 : 1));
    const col = player.powerT > 0 ? "#a85cf6" : "#48e0ff";
    projectiles.push({ x: player.x + 16 + player.facing * 24, y: player.y + 24, vx: player.facing * 640, vy: 0, dmg, owner: "player", col, r: 10, life: 2.4 });
    playSfx("magic_cast");
  }
  function usePotion() {
    if (!player || !player.alive || player.potions <= 0 || player.hp >= player.maxHp) return;
    player.potions--;
    const heal = Math.min(45, player.maxHp - player.hp);
    player.hp += heal;
    emitBurst(player.x + 16, player.y + 30, "#4ad680", 16, 130, -40);
    addText(player.x + 16, player.y - 10, `+${heal} HP`, "#4ad680");
    playSfx("potion");
  }
  function hurtPlayer(dmg, kb) {
    if (!player.alive || player.invuln > 0) return;
    player.hp = Math.max(0, player.hp - dmg);
    player.invuln = 0.85; player.hurtT = 0.28; player.vx = kb * 250; player.vy = -230; player.onGround = false;
    emitBurst(player.x + 16, player.y + 30, "#e6384a", 14, 165);
    addText(player.x + 16, player.y - 10, `-${dmg}`, "#ff5662");
    shake(7.5, 0.22); playSfx("player_hurt");
    if (player.hp <= 0) { player.alive = false; player.anim = "death"; player.animT = 0; }
  }

  function handleAction(act) {
    playSfx("menu_select");
    if (act === "play") startLevel(save.unlocked);
    else if (act === "level_select") state = "level_select";
    else if (act === "settings") state = "settings";
    else if (act === "menu") state = "menu";
    else if (act === "resume") state = "playing";
    else if (act === "restart") startLevel(currentLevelId);
    else if (act === "next_level") startLevel(Math.min(4, currentLevelId + 1));
    else if (act.startsWith("lvl_")) {
      const id = Number(act.slice(4));
      if (id <= save.unlocked) startLevel(id);
    } else if (act === "cycle_sfx") {
      const v = [0, 0.35, 0.7, 1.0];
      save.sfx = v[(v.findIndex((x) => Math.abs(x - save.sfx) < 0.05) + 1) % v.length];
      persistSave();
    } else if (act === "toggle_shake") { save.shake = !save.shake; persistSave(); }
    else if (act === "toggle_ctrl") { save.showControls = !save.showControls; persistSave(); }
    else if (act === "reset_save") {
      save.unlocked = 1; save.completed = []; save.totalCoins = 0; save.bestCoins = { 1: 0, 2: 0, 3: 0, 4: 0 };
      persistSave();
    }
  }

  function updateGameplay(dt) {
    level.t += dt;
    const p = player;
    p.atkT = Math.max(0, p.atkT - dt);
    p.atkCd = Math.max(0, p.atkCd - dt);
    p.magCd = Math.max(0, p.magCd - dt);
    p.invuln = Math.max(0, p.invuln - dt);
    p.hurtT = Math.max(0, p.hurtT - dt);
    p.powerT = Math.max(0, p.powerT - dt);

    if (p.alive) {
      p.mp = Math.min(p.maxMp, p.mp + (p.powerT > 0 ? 14.5 : 9) * dt);
      let md = 0;
      if (keys.has("KeyA") || keys.has("ArrowLeft")) md -= 1;
      if (keys.has("KeyD") || keys.has("ArrowRight")) md += 1;
      const sprint = keys.has("ShiftLeft") || keys.has("ShiftRight");
      const maxS = (sprint ? RUN_SPD : WALK_SPD) * (p.powerT > 0 ? 1.22 : 1);
      p.running = sprint && md !== 0;
      if (md !== 0) {
        if (p.atkT <= 0) p.facing = md;
        p.vx = Math.max(-maxS, Math.min(maxS, p.vx + md * ACCEL * dt));
      } else {
        if (Math.abs(p.vx) <= FRIC * dt) p.vx = 0;
        else p.vx -= Math.sign(p.vx) * FRIC * dt;
      }
      if (p.onGround) { p.coyote = 0.11; p.jumps = 0; } else p.coyote = Math.max(0, p.coyote - dt);
      if (p.jumpBuf > 0) {
        p.jumpBuf = Math.max(0, p.jumpBuf - dt);
        if (p.coyote > 0) {
          p.vy = JUMP_V; p.onGround = false; p.coyote = 0; p.jumpBuf = 0; p.jumps = 1;
          emitBurst(p.x + 16, p.y + p.h, "#989ca8", 7, 90, 140); playSfx("jump");
        } else if (p.jumps < 2) {
          p.vy = DJUMP_V; p.jumpBuf = 0; p.jumps = 2;
          emitBurst(p.x + 16, p.y + p.h, "#48e0ff", 12, 130, 40); playSfx("double_jump");
        }
      }
    } else p.vx *= Math.max(0, 1 - 6 * dt);

    p.vy = Math.min(MAX_FALL, p.vy + GRAVITY * dt);
    p.x = Math.max(0, Math.min(level.width - p.w, p.x + p.vx * dt));
    for (const t of level.tiles) {
      if (rectsOverlap(p, t)) {
        if (p.vx > 0) p.x = t.x - p.w; else if (p.vx < 0) p.x = t.x + t.w;
        p.vx = 0;
      }
    }
    p.y += p.vy * dt;
    p.onGround = false;
    for (const t of level.tiles) {
      if (rectsOverlap(p, t)) {
        if (p.vy > 0) { p.y = t.y - p.h; p.vy = 0; p.onGround = true; }
        else if (p.vy < 0) { p.y = t.y + t.h; p.vy = 0; }
      }
    }
    if (!p.onGround && p.vy >= 0) {
      const probe = { x: p.x, y: p.y + 1, w: p.w, h: p.h };
      for (const t of level.tiles) if (rectsOverlap(probe, t)) { p.y = t.y - p.h; p.vy = 0; p.onGround = true; break; }
    }
    if (p.y > level.height + 120 && p.alive) { p.hp = 0; p.alive = false; p.deadDone = true; }

    // Player anim state
    const nextAnim = !p.alive ? "death" : p.hurtT > 0 ? "hurt" : p.atkT > 0 ? "attack"
      : !p.onGround ? (p.vy < 0 ? "jump" : "fall") : (Math.abs(p.vx) > 260 || p.running) ? "run"
      : Math.abs(p.vx) > 20 ? "walk" : "idle";
    if (nextAnim !== p.anim) { p.anim = nextAnim; p.animT = 0; }
    const [, cnt, spd] = PLAYER_ROWS[p.anim];
    p.animT += dt * spd;
    if (p.anim === "death" && p.animT >= cnt + 2) p.deadDone = true;

    // Camera
    const dxCam = Math.max(0, Math.min(level.width - W, p.x + 16 + p.facing * 95 - W * 0.5));
    const dyCam = Math.max(0, Math.min(level.height - H, p.y + 31 - H * 0.56));
    cam.x += (dxCam - cam.x) * Math.min(1, 7.5 * dt);
    cam.y += (dyCam - cam.y) * Math.min(1, 7.5 * dt);
    if (cam.shakeT > 0) {
      cam.shakeT = Math.max(0, cam.shakeT - dt);
      const m = cam.shakeInt * (cam.shakeT / 0.25 + 0.35);
      cam.ox = (Math.random() * 2 - 1) * m; cam.oy = (Math.random() * 2 - 1) * m;
    } else { cam.ox = 0; cam.oy = 0; cam.shakeInt = 0; }

    // Collectibles
    for (const c of level.collectibles) {
      if (c.got) continue;
      c.t += dt * 7;
      c.y = c.by + Math.sin(c.t * 0.7) * 5;
      if (p.alive && rectsOverlap(p, { x: c.x - 14, y: c.y - 14, w: 28, h: 28 })) {
        c.got = true;
        if (c.kind === "coin") { p.coins++; emitBurst(c.x, c.y, "#f2c456", 9, 110); addText(c.x, c.y - 10, "+1", "#f2c456"); playSfx("coin"); }
        else if (c.kind === "potion") { p.potions++; emitBurst(c.x, c.y, "#4ad680", 12, 120); addText(c.x, c.y - 10, "+1 POTION", "#4ad680"); playSfx("potion"); }
        else if (c.kind === "magic") { p.mp = Math.min(p.maxMp, p.mp + 40); emitBurst(c.x, c.y, "#48e0ff", 12, 120); addText(c.x, c.y - 10, "+40 MAGIC", "#48e0ff"); playSfx("magic_cast"); }
        else { p.powerT = 10; p.mp = Math.min(p.maxMp, p.mp + 35); emitBurst(c.x, c.y, "#a85cf6", 20, 180); addText(c.x, c.y - 12, "SHADOW SURGE!", "#a85cf6"); playSfx("powerup"); }
      }
    }

    // Hazards
    for (const hz of level.hazards) {
      if (p.alive && rectsOverlap(p, hz)) { hurtPlayer(hz.dmg, -p.facing); p.vy = -520; }
    }

    // Sword hitbox
    const swordBox = (p.atkT >= 0.04 && p.atkT <= 0.22)
      ? { x: p.facing >= 0 ? p.x + p.w - 6 : p.x - 50, y: p.y - 4, w: 56, h: p.h + 4 } : null;
    const swordDmg = Math.round(24 * (p.powerT > 0 ? 1.55 : 1));

    // Enemies
    for (const e of level.enemies) {
      if (!e.alive) continue;
      e.t += dt * 7.5; e.flash = Math.max(0, e.flash - dt); e.cd = Math.max(0, e.cd - dt);
      const ex = (p.x + 16) - (e.x + 20), ey = (p.y + 31) - (e.y + 26), d = Math.hypot(ex, ey);
      if (e.fly) {
        if (p.alive && d < 440) {
          e.facing = ex >= 0 ? 1 : -1;
          const tx = p.x + 16 - e.facing * 170, ty = p.y - 60 + Math.sin(e.t * 0.9) * 26;
          e.vx = Math.max(-e.spd, Math.min(e.spd, e.vx + (tx - e.x) * 2.2 * dt));
          e.vy = Math.max(-e.spd, Math.min(e.spd, e.vy + (ty - e.y) * 2.4 * dt));
          if (e.cd <= 0 && d < 400) {
            e.cd = 2.1; const a = Math.atan2(ey, ex);
            projectiles.push({ x: e.x + 20, y: e.y + 26, vx: Math.cos(a) * 310, vy: Math.sin(a) * 310, dmg: e.dmg, owner: "enemy", col: e.col, r: 7, life: 2.2 });
          }
        } else {
          if (e.x < e.pl) e.vx = e.spd * 0.65; else if (e.x > e.pr) e.vx = -e.spd * 0.65;
          e.facing = e.vx >= 0 ? 1 : -1;
          e.vy = (e.hy + Math.sin(e.t * 0.8) * 24 - e.y) * 3;
        }
        e.x += e.vx * dt; e.y += e.vy * dt;
      } else {
        if (e.flash <= 0) {
          if (p.alive && Math.abs(ex) < 320 && Math.abs(ey) < 110) { e.facing = ex >= 0 ? 1 : -1; e.vx = e.facing * e.spd * 1.25; }
          else { if (e.x <= e.pl) e.facing = 1; else if (e.x >= e.pr) e.facing = -1; e.vx = e.facing * e.spd * 0.8; }
        }
        e.vy = Math.min(MAX_FALL, e.vy + GRAVITY * dt);
        e.x += e.vx * dt;
        for (const t of level.tiles) if (rectsOverlap(e, t)) { e.x = e.vx > 0 ? t.x - e.w : t.x + t.w; e.facing *= -1; e.vx = -e.vx; }
        e.y += e.vy * dt;
        let og = false;
        for (const t of level.tiles) if (rectsOverlap(e, t)) { if (e.vy > 0) { e.y = t.y - e.h; e.vy = 0; og = true; } else { e.y = t.y + t.h; e.vy = 0; } }
        if (og && e.flash <= 0) {
          const pr = { x: e.facing > 0 ? e.x + e.w + 6 : e.x - 10, y: e.y + e.h + 2, w: 4, h: 8 };
          if (!level.tiles.some((t) => rectsOverlap(pr, t))) { e.facing *= -1; e.vx = e.facing * e.spd * 0.8; }
        }
      }
      if (swordBox && !p.hitIds.has(e) && rectsOverlap(swordBox, e)) {
        p.hitIds.add(e); damageEnemy(e, swordDmg, p.facing, false);
      }
      if (e.alive && p.alive && rectsOverlap(p, e)) hurtPlayer(e.dmg, p.x >= e.x ? 1 : -1);
    }

    // Boss
    const b = level.boss;
    if (b && b.alive) {
      if (!b.active && p.x + 16 >= level.triggerX) { b.active = true; playSfx("boss_roar"); shake(9, 0.4); }
      updateBoss(b, dt);
      if (b.active) {
        if (swordBox && !p.hitIds.has(b) && rectsOverlap(swordBox, b)) { p.hitIds.add(b); damageBoss(b, swordDmg, false); }
        if (b.alive && p.alive && rectsOverlap(p, b)) hurtPlayer(b.dmg, p.x >= b.x ? 1 : -1);
      }
    }

    // Projectiles
    for (const pr of projectiles) {
      pr.life -= dt; pr.x += pr.vx * dt; pr.y += pr.vy * dt;
      const box = { x: pr.x - pr.r, y: pr.y - pr.r, w: pr.r * 2, h: pr.r * 2 };
      if (pr.life <= 0 || level.tiles.some((t) => rectsOverlap(box, t))) { pr.life = 0; emitBurst(pr.x, pr.y, pr.col, 10, 140, 20); continue; }
      if (pr.owner === "player") {
        for (const e of level.enemies) if (e.alive && rectsOverlap(box, e)) { damageEnemy(e, pr.dmg, Math.sign(pr.vx), true); pr.life = 0; break; }
        if (pr.life > 0 && b && b.alive && b.active && rectsOverlap(box, b)) { damageBoss(b, pr.dmg, true); pr.life = 0; }
      } else if (p.alive && rectsOverlap(box, p)) {
        hurtPlayer(pr.dmg, Math.sign(pr.vx) || -1); emitBurst(pr.x, pr.y, pr.col, 10, 140, 20); pr.life = 0;
      }
    }
    projectiles = projectiles.filter((pr) => pr.life > 0);

    // Particles & Floating text
    for (const pt of particles) { pt.life -= dt; pt.vy += pt.grav * dt; pt.x += pt.vx * dt; pt.y += pt.vy * dt; }
    particles = particles.filter((pt) => pt.life > 0);
    for (const tx of texts) { tx.life -= dt; tx.y -= 48 * dt; }
    texts = texts.filter((tx) => tx.life > 0);

    // Victory / Game Over
    if (b && !b.alive && !victoryDone) {
      victoryDone = true;
      if (!save.completed.includes(level.id)) save.completed.push(level.id);
      if (level.id < 4 && save.unlocked < level.id + 1) save.unlocked = level.id + 1;
      save.totalCoins += p.coins;
      save.bestCoins[level.id] = Math.max(save.bestCoins[level.id] || 0, p.coins);
      persistSave();
      state = "victory";
    } else if (!p.alive && p.deadDone) {
      playSfx("game_over");
      state = "game_over";
    }
  }

  function damageEnemy(e, dmg, kb, magic) {
    e.hp = Math.max(0, e.hp - dmg); e.flash = 0.16; e.vx = kb * 190; if (!e.fly) e.vy = -140;
    emitBurst(e.x + 20, e.y + 26, magic ? "#48e0ff" : "#ffe088", magic ? 18 : 10, 190);
    addText(e.x + 20, e.y - 8, `-${dmg}`, "#ffe082");
    playSfx(magic ? "magic_hit" : "hit_enemy");
    if (e.hp <= 0) {
      e.alive = false;
      emitBurst(e.x + 20, e.y + 26, e.col, 22, 210);
      level.collectibles.push({ x: e.x + 20, y: e.y + 26, by: e.y + 26, kind: "coin", got: false, t: 0 });
    }
  }
  function damageBoss(b, dmg, magic) {
    b.hp = Math.max(0, b.hp - dmg); b.flash = 0.14;
    emitBurst(b.x + b.w / 2, b.y + b.h / 2, magic ? "#48e0ff" : "#ffe088", 16, 200);
    addText(b.x + b.w / 2, b.y - 12, `-${dmg}`, "#ffd676");
    playSfx(magic ? "magic_hit" : "hit_enemy");
    if (b.phase === 1 && b.hp <= b.maxHp * 0.5 && b.hp > 0) {
      b.phase = 2; emitBurst(b.x + b.w / 2, b.y + b.h / 2, b.col, 34, 260);
      addText(b.x + b.w / 2, b.y - 30, "ENRAGED!", b.col); playSfx("boss_roar"); shake(11, 0.35);
    }
    if (b.hp <= 0) {
      b.alive = false; emitBurst(b.x + b.w / 2, b.y + b.h / 2, b.col, 50, 310);
      shake(14, 0.5); playSfx("victory");
    }
  }
  function updateBoss(b, dt) {
    b.t += dt * 4.5; b.flash = Math.max(0, b.flash - dt);
    if (!b.active) { b.pose = Math.floor(b.t) % 2; return; }
    const dx = (player.x + 16) - (b.x + b.w / 2), dy = (player.y + 31) - (b.y + b.h / 2);
    if (b.ai === "idle") b.facing = dx >= 0 ? 1 : -1;
    b.aiT -= dt;
    const enr = b.phase === 2;
    if (b.ai === "idle") {
      b.pose = Math.floor(b.t) % 2;
      if (b.key === "fortress") {
        const tx = player.x + (dx > 0 ? -240 : 240), ty = b.gy - 210 + Math.sin(b.t) * 32;
        b.vx = Math.max(-b.spd, Math.min(b.spd, (tx - b.x) * 1.6));
        b.vy = Math.max(-140, Math.min(140, (ty - b.y) * 2.2));
      } else b.vx = Math.sign(dx) * b.spd * (enr ? 1.15 : 0.85);
      if (b.aiT <= 0) { b.ai = "windup"; b.aiT = enr ? 0.36 : 0.48; b.vx = 0; b.vy = 0; b.cycle = (b.cycle + 1) % 3; }
    } else if (b.ai === "windup") {
      b.pose = 2;
      if (b.aiT <= 0) {
        b.pose = 3;
        const base = Math.atan2(dy, dx);
        if (b.cycle === 0) {
          const n = b.key === "fortress" ? (enr ? 7 : 5) : (enr ? 5 : 3);
          for (let i = 0; i < n; i++) {
            const a = base + (i - (n - 1) / 2) * 0.22;
            projectiles.push({ x: b.x + b.w / 2, y: b.y + b.h / 2, vx: Math.cos(a) * 380, vy: Math.sin(a) * 380, dmg: b.dmg, owner: "enemy", col: b.col, r: 9, life: 2.5 });
          }
          playSfx("magic_cast");
        } else if (b.cycle === 1) {
          b.vx = Math.sign(dx) * (enr ? 560 : 460);
          if (b.key === "caverns") b.vy = -580;
          playSfx("sword_slash"); shake(7, 0.2);
        } else {
          const bolts = b.key === "fortress" ? (enr ? 6 : 4) : 3;
          for (let i = 0; i < bolts; i++) {
            const mx = b.al + 80 + Math.random() * (b.ar - b.al - 160);
            projectiles.push({ x: mx, y: b.gy - 460, vx: 0, vy: enr ? 400 : 340, dmg: b.dmg, owner: "enemy", col: b.col, r: 10, life: 2.2 });
          }
          shake(8, 0.25); playSfx("boss_roar");
        }
        b.ai = "recover"; b.aiT = enr ? 0.55 : 0.8;
      }
    } else {
      b.pose = 3; b.vx *= Math.max(0, 1 - 4 * dt);
      if (b.aiT <= 0) { b.ai = "idle"; b.aiT = enr ? 0.8 : 1.2; }
    }
    if (b.key !== "fortress") b.vy = Math.min(MAX_FALL, b.vy + GRAVITY * dt);
    b.x = Math.max(b.al + 16, Math.min(b.ar - b.w - 16, b.x + b.vx * dt));
    b.y += b.vy * dt;
    if (b.key !== "fortress" && b.y + b.h >= b.gy) { b.y = b.gy - b.h; b.vy = 0; }
    else if (b.key === "fortress") b.y = Math.max(b.gy - 290, Math.min(b.gy - b.h - 14, b.y));
  }

  // Rendering helpers
  function drawSprite(img, sx, sy, sw, sh, dx, dy, dw, dh, flip = false) {
    if (!img) return;
    ctx.save();
    if (flip) { ctx.translate(dx + dw, dy); ctx.scale(-1, 1); ctx.drawImage(img, sx, sy, sw, sh, 0, 0, dw, dh); }
    else ctx.drawImage(img, sx, sy, sw, sh, dx, dy, dw, dh);
    ctx.restore();
  }
  function drawPanel(x, y, w, h, border = "#bc9856", alpha = 0.9) {
    ctx.fillStyle = `rgba(20,22,34,${alpha})`;
    ctx.fillRect(x, y, w, h);
    ctx.strokeStyle = border; ctx.lineWidth = 2; ctx.strokeRect(x, y, w, h);
  }
  function drawBtn(b) {
    const hov = b.enabled !== false && mouse.x >= b.x && mouse.x <= b.x + b.w && mouse.y >= b.y && mouse.y <= b.y + b.h;
    ctx.fillStyle = hov ? "#22263a" : (b.enabled !== false ? "#12141e" : "#0e0f16");
    ctx.fillRect(b.x, b.y, b.w, b.h);
    ctx.strokeStyle = hov ? (b.accent || "#bc9856") : (b.enabled !== false ? "#4e567a" : "#2e303c");
    ctx.lineWidth = 2; ctx.strokeRect(b.x, b.y, b.w, b.h);
    ctx.fillStyle = b.enabled !== false ? "#e8eaf4" : "#606476";
    ctx.font = "bold 20px Georgia, serif"; ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.fillText(b.label, b.x + b.w / 2, b.y + b.h / 2);
  }
  function drawBackdrop() {
    ctx.fillStyle = "#0b0c12"; ctx.fillRect(0, 0, W, H);
    const far = imgs.bg_castle_far;
    if (far) {
      const sh = -Math.floor(uiTime * 14) % far.width;
      ctx.drawImage(far, sh - far.width, 0); ctx.drawImage(far, sh, 0);
    }
    ctx.fillStyle = "rgba(8,9,16,0.62)"; ctx.fillRect(0, 0, W, H);
  }

  function render() {
    buttons = [];
    if (state === "menu") {
      drawBackdrop();
      const f = Math.floor(uiTime * 5) % 4;
      drawSprite(imgs.player, f * 96, 0, 96, 96, 150, 295 + Math.sin(uiTime * 2.2) * 5, 192, 192);
      ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.fillStyle = "#1a6286"; ctx.font = "bold 64px Georgia, serif"; ctx.fillText("SHADOW QUEST", W / 2, 128);
      ctx.fillStyle = "#e8eaf4"; ctx.fillText("SHADOW QUEST", W / 2, 122);
      ctx.fillStyle = "#bc9856"; ctx.font = "bold 22px Georgia, serif"; ctx.fillText("CHRONICLES OF THE NIGHT WANDERER", W / 2, 178);
      ctx.fillStyle = "#969cb2"; ctx.font = "18px Segoe UI, sans-serif";
      ctx.fillText(`Worlds Unlocked: ${save.unlocked}/4   |   Total Coins: ${save.totalCoins}`, W / 2, 236);
      buttons = [
        { x: W / 2 - 140, y: 290, w: 280, h: 52, label: "PLAY", action: "play", accent: "#48e0ff" },
        { x: W / 2 - 140, y: 358, w: 280, h: 52, label: "LEVEL SELECT", action: "level_select", accent: "#bc9856" },
        { x: W / 2 - 140, y: 426, w: 280, h: 52, label: "SETTINGS", action: "settings", accent: "#bc9856" },
      ];
      buttons.forEach(drawBtn);
      drawPanel(W - 360, 290, 310, 225, "#4e567a", 0.85);
      ctx.textAlign = "left"; ctx.fillStyle = "#48e0ff"; ctx.font = "bold 20px Georgia, serif";
      ctx.fillText("CONTROLS", W - 340, 318);
      const ctrl = [
        ["A / D / Arrows", "Move (Shift Sprint)"], ["Space", "Jump / Double Jump"],
        ["LMB or J", "Sword Attack"], ["RMB or K", "Arcane Bolt (Magic)"],
        ["Q / ESC", "Health Potion / Pause"],
      ];
      ctrl.forEach(([k, d], i) => {
        ctx.fillStyle = "#f2c456"; ctx.font = "14px Segoe UI, sans-serif"; ctx.fillText(k, W - 340, 355 + i * 30);
        ctx.fillStyle = "#969cb2"; ctx.fillText(d, W - 215, 355 + i * 30);
      });
      return;
    }

    if (state === "level_select") {
      drawBackdrop();
      ctx.textAlign = "center"; ctx.fillStyle = "#e8eaf4"; ctx.font = "bold 36px Georgia, serif";
      ctx.fillText("SELECT REALM", W / 2, 66);
      const cw = 276, ch = 410, gap = 24, sx = (W - (cw * 4 + gap * 3)) / 2;
      WORLDS.forEach((w, i) => {
        const x = sx + i * (cw + gap), y = 130;
        const unl = w.id <= save.unlocked, comp = save.completed.includes(w.id);
        const acc = unl ? w.accent : "#484c5c";
        drawPanel(x, y, cw, ch, acc, 0.92);
        ctx.fillStyle = w.skyBot; ctx.fillRect(x + 12, y + 12, cw - 24, 118);
        if (imgs[`bg_${w.key}_far`]) ctx.drawImage(imgs[`bg_${w.key}_far`], x + 12, y + 12, cw - 24, 118);
        if (!unl) { ctx.fillStyle = "rgba(8,8,14,0.7)"; ctx.fillRect(x + 12, y + 12, cw - 24, 118); }
        ctx.textAlign = "left";
        ctx.fillStyle = comp ? "#4ad680" : (unl ? "#48e0ff" : "#d03042");
        ctx.font = "bold 13px Segoe UI, sans-serif"; ctx.fillText(comp ? "COMPLETED" : (unl ? "UNLOCKED" : "LOCKED"), x + 18, y + 152);
        ctx.fillStyle = unl ? "#e8eaf4" : "#969cb2"; ctx.font = "bold 20px Georgia, serif";
        ctx.fillText(`${w.id}. ${w.name}`, x + 18, y + 182);
        ctx.fillStyle = acc; ctx.font = "14px Segoe UI, sans-serif"; ctx.fillText(`Boss: ${w.bossName}`, x + 18, y + 210);
        ctx.fillStyle = "#f2c456"; ctx.fillText(`Best Coins: ${save.bestCoins[w.id] || 0}`, x + 18, y + 322);
        const btn = { x: x + 24, y: y + ch - 62, w: cw - 48, h: 44, label: comp ? "REPLAY" : (unl ? "ENTER" : "LOCKED"), action: `lvl_${w.id}`, accent: acc, enabled: unl };
        buttons.push(btn); drawBtn(btn);
      });
      const back = { x: W / 2 - 110, y: 586, w: 220, h: 48, label: "BACK TO MENU", action: "menu", accent: "#bc9856" };
      buttons.push(back); drawBtn(back);
      return;
    }

    if (state === "settings") {
      drawBackdrop();
      drawPanel(W / 2 - 260, 120, 520, 440, "#bc9856", 0.94);
      ctx.textAlign = "center"; ctx.fillStyle = "#e8eaf4"; ctx.font = "bold 34px Georgia, serif";
      ctx.fillText("SETTINGS", W / 2, 168);
      buttons = [
        { x: W / 2 - 200, y: 215, w: 400, h: 46, label: `SFX Volume: ${Math.round(save.sfx * 100)}%`, action: "cycle_sfx", accent: "#48e0ff" },
        { x: W / 2 - 200, y: 275, w: 400, h: 46, label: `Screen Shake: ${save.shake ? "ON" : "OFF"}`, action: "toggle_shake", accent: "#bc9856" },
        { x: W / 2 - 200, y: 335, w: 400, h: 46, label: `Controls Hint: ${save.showControls ? "ON" : "OFF"}`, action: "toggle_ctrl", accent: "#bc9856" },
        { x: W / 2 - 200, y: 395, w: 400, h: 46, label: "Reset Saved Progress", action: "reset_save", accent: "#d03042" },
        { x: W / 2 - 120, y: 472, w: 240, h: 48, label: "BACK", action: "menu", accent: "#bc9856" },
      ];
      buttons.forEach(drawBtn);
      return;
    }

    // Active world render
    const meta = level.meta;
    const grad = ctx.createLinearGradient(0, 0, 0, H);
    grad.addColorStop(0, meta.skyTop); grad.addColorStop(1, meta.skyBot);
    ctx.fillStyle = grad; ctx.fillRect(0, 0, W, H);

    for (const [img, fac] of [[imgs[`bg_${meta.key}_far`], 0.18], [imgs[`bg_${meta.key}_mid`], 0.45]]) {
      if (!img) continue;
      const off = -Math.floor(cam.x * fac) % img.width;
      ctx.drawImage(img, off - img.width, 0); ctx.drawImage(img, off, 0);
    }
    ctx.fillStyle = meta.fog; ctx.fillRect(0, H - 170, W, 170);

    const cx = Math.floor(cam.x - cam.ox), cy = Math.floor(cam.y - cam.oy);
    const tileImg = imgs[`tiles_${meta.key}`];
    for (const t of level.tiles) {
      const sx = t.x - cx, sy = t.y - cy;
      if (sx + TS < 0 || sx > W) continue;
      if (tileImg) ctx.drawImage(tileImg, t.top ? 0 : TS, 0, TS, TS, sx, sy, TS, TS);
    }
    for (const hz of level.hazards) {
      const sx = hz.x - cx, sy = hz.y - cy;
      ctx.fillStyle = hz.kind === "lava" ? "#ba2412" : "#142c60";
      ctx.fillRect(sx, sy, hz.w, hz.h);
      ctx.fillStyle = hz.kind === "lava" ? "#f45c1c" : "#4ca8f5";
      ctx.fillRect(sx, sy, hz.w, 12);
    }
    const cRows = { coin: 0, potion: 1, magic: 2, powerup: 3 };
    for (const c of level.collectibles) {
      if (c.got) continue;
      const sx = c.x - cx, sy = c.y - cy;
      if (sx < -40 || sx > W + 40) continue;
      drawSprite(imgs.collectibles, (Math.floor(c.t) % 4) * 36, cRows[c.kind] * 36, 36, 36, sx - 18, sy - 18, 36, 36);
    }
    for (const e of level.enemies) {
      if (!e.alive) continue;
      const sx = e.x - cx, sy = e.y - cy;
      if (sx < -80 || sx > W + 80) continue;
      drawSprite(imgs.enemies, (Math.floor(e.t) % 4) * 72, ENEMY_ROWS[e.kind] * 72, 72, 72, sx - 16, sy - 16, 72, 72, e.facing < 0);
      if (e.hp < e.maxHp) {
        ctx.fillStyle = "#101018"; ctx.fillRect(sx - 1, sy - 12, 42, 7);
        ctx.fillStyle = "#d03042"; ctx.fillRect(sx, sy - 11, Math.floor(40 * e.hp / e.maxHp), 5);
      }
    }
    const b = level.boss;
    if (b && b.alive) {
      const bi = imgs[`boss_${b.key}`];
      if (bi) {
        const fw = bi.width / 4, fh = bi.height;
        drawSprite(bi, (b.pose % 4) * fw, 0, fw, fh, b.x + b.w / 2 - fw / 2 - cx, b.y + b.h - fh + 8 - cy, fw, fh, b.facing < 0);
      }
    }
    // Player
    if (!(player.invuln > 0 && player.alive && Math.floor(player.invuln * 18) % 2 === 0)) {
      const [row, cnt] = PLAYER_ROWS[player.anim];
      const idx = ["death", "attack", "hurt"].includes(player.anim) ? Math.min(cnt - 1, Math.floor(player.animT)) : Math.floor(player.animT) % cnt;
      drawSprite(imgs.player, idx * 96, row * 96, 96, 96, player.x + 16 - 48 - cx, player.y + player.h - 96 + 8 - cy, 96, 96, player.facing < 0);
    }
    // Projectiles & Particles
    for (const pr of projectiles) {
      const sx = pr.x - cx, sy = pr.y - cy;
      ctx.fillStyle = pr.col; ctx.beginPath(); ctx.arc(sx, sy, pr.r, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = "#eefcff"; ctx.beginPath(); ctx.arc(sx, sy, pr.r * 0.45, 0, Math.PI * 2); ctx.fill();
    }
    for (const pt of particles) {
      ctx.globalAlpha = Math.max(0, pt.life / pt.max);
      ctx.fillStyle = pt.color; ctx.beginPath(); ctx.arc(pt.x - cx, pt.y - cy, pt.sz, 0, Math.PI * 2); ctx.fill();
    }
    ctx.globalAlpha = 1;
    ctx.font = "bold 18px Georgia, serif"; ctx.textAlign = "center";
    for (const tx of texts) { ctx.fillStyle = tx.color; ctx.fillText(tx.text, tx.x - cx, tx.y - cy); }

    // HUD
    drawPanel(16, 14, 326, 114, "#4e567a", 0.8);
    const drawBar = (x, y, w, h, v, m, fg, bg, lbl) => {
      ctx.fillStyle = bg; ctx.fillRect(x, y, w, h);
      ctx.fillStyle = fg; ctx.fillRect(x, y, Math.max(0, Math.floor(w * v / m)), h);
      ctx.strokeStyle = "#4e567a"; ctx.lineWidth = 1.5; ctx.strokeRect(x, y, w, h);
      if (lbl) { ctx.fillStyle = "#e8eaf4"; ctx.font = "13px Segoe UI, sans-serif"; ctx.textAlign = "left"; ctx.fillText(`${lbl} ${Math.floor(v)}/${m}`, x + 8, y + h / 2 + 1); }
    };
    drawBar(30, 28, 224, 20, player.hp, player.maxHp, "#d03042", "#661420", "HP");
    drawBar(30, 56, 224, 18, player.mp, player.maxMp, "#48e0ff", "#1a6286", "MP");
    ctx.textAlign = "left"; ctx.font = "bold 17px Georgia, serif";
    ctx.fillStyle = "#f2c456"; ctx.fillText(`Coins: ${player.coins}`, 30, 98);
    ctx.fillStyle = "#4ad680"; ctx.fillText(`Potions [Q]: ${player.potions}`, 160, 98);

    // Top-right world badge
    ctx.font = "bold 18px Georgia, serif";
    const titleStr = `WORLD ${level.id}: ${meta.name.toUpperCase()}`;
    const bw = Math.max(310, ctx.measureText(titleStr).width + 36);
    drawPanel(W - bw - 16, 14, bw, 62, meta.accent, 0.8);
    ctx.fillStyle = "#e8eaf4"; ctx.fillText(titleStr, W - bw, 35);
    ctx.fillStyle = meta.accent; ctx.font = "14px Segoe UI, sans-serif"; ctx.fillText(meta.subtitle, W - bw, 58);

    if (b && b.active && b.alive) {
      drawPanel(W / 2 - 296, H - 106, 592, 62, b.col, 0.88);
      ctx.textAlign = "center"; ctx.fillStyle = b.col; ctx.font = "bold 18px Georgia, serif";
      ctx.fillText(`${b.name.toUpperCase()}${b.phase >= 2 ? " — ENRAGED" : ""}`, W / 2, H - 84);
      drawBar(W / 2 - 280, H - 68, 560, 18, b.hp, b.maxHp, b.col, "#2c121c", "");
    }

    if (state === "paused") {
      ctx.fillStyle = "rgba(6,7,12,0.68)"; ctx.fillRect(0, 0, W, H);
      drawPanel(W / 2 - 190, 175, 380, 310, "#bc9856", 0.94);
      ctx.textAlign = "center"; ctx.fillStyle = "#e8eaf4"; ctx.font = "bold 36px Georgia, serif"; ctx.fillText("PAUSED", W / 2, 224);
      buttons = [
        { x: W / 2 - 130, y: 266, w: 260, h: 48, label: "RESUME", action: "resume", accent: "#48e0ff" },
        { x: W / 2 - 130, y: 326, w: 260, h: 48, label: "RESTART LEVEL", action: "restart", accent: "#bc9856" },
        { x: W / 2 - 130, y: 386, w: 260, h: 48, label: "MAIN MENU", action: "menu", accent: "#bc9856" },
      ];
      buttons.forEach(drawBtn);
    } else if (state === "victory") {
      ctx.fillStyle = "rgba(6,10,14,0.72)"; ctx.fillRect(0, 0, W, H);
      drawPanel(W / 2 - 260, 150, 520, 390, "#f2c456", 0.95);
      ctx.textAlign = "center"; ctx.fillStyle = "#f2c456"; ctx.font = "bold 34px Georgia, serif";
      ctx.fillText(level.id === 4 ? "SHADOW LORD VANQUISHED!" : "BOSS DEFEATED!", W / 2, 206);
      ctx.fillStyle = "#e8eaf4"; ctx.font = "bold 22px Georgia, serif"; ctx.fillText(`Level Completed: ${meta.name}`, W / 2, 260);
      ctx.fillStyle = "#f2c456"; ctx.fillText(`Coins Collected: ${player.coins}`, W / 2, 312);
      buttons = [
        { x: W / 2 - 165, y: 368, w: 330, h: 50, label: level.id < 4 ? "CONTINUE TO NEXT WORLD" : "LEVEL SELECT", action: level.id < 4 ? "next_level" : "level_select", accent: "#48e0ff" },
        { x: W / 2 - 130, y: 434, w: 260, h: 44, label: "MAIN MENU", action: "menu", accent: "#bc9856" },
      ];
      buttons.forEach(drawBtn);
    } else if (state === "game_over") {
      ctx.fillStyle = "rgba(16,4,8,0.75)"; ctx.fillRect(0, 0, W, H);
      drawPanel(W / 2 - 220, 175, 440, 320, "#d03042", 0.95);
      ctx.textAlign = "center"; ctx.fillStyle = "#d03042"; ctx.font = "bold 36px Georgia, serif"; ctx.fillText("YOU HAVE FALLEN", W / 2, 232);
      ctx.fillStyle = "#969cb2"; ctx.font = "18px Segoe UI, sans-serif"; ctx.fillText(`Defeated in ${meta.name}`, W / 2, 276);
      buttons = [
        { x: W / 2 - 135, y: 324, w: 270, h: 50, label: "RETRY LEVEL", action: "restart", accent: "#48e0ff" },
        { x: W / 2 - 135, y: 390, w: 270, h: 48, label: "MAIN MENU", action: "menu", accent: "#bc9856" },
      ];
      buttons.forEach(drawBtn);
    }
  }

  let last = performance.now();
  function loop(now) {
    const dt = Math.min(0.05, (now - last) / 1000);
    last = now;
    uiTime += dt;
    if (state === "playing") updateGameplay(dt);
    render();
    requestAnimationFrame(loop);
  }

  loadAllAssets().then(() => {
    loadingEl.classList.add("hidden");
    requestAnimationFrame(loop);
  });
})();
