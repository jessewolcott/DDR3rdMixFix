-- Scripted boot for the 3rd-era mixes (DDR3rdMixFix). Port names follow DDRShine's harness
-- (H:/Github/DDRShine/tools/mame/lua/navigate.lua): DIP 4 = flash, coins, P1 Start, pad arrows.
--
-- DDR3_SEQ: path of a sequence file, one action per line ("#" comments):
--   <t> coin                      insert one coin (Coin 1)
--   <t> press <keys> [dur]        press keys together for dur s (0.15); keys: L D U R S (P1 Start),
--                                 l d u r s (P2), A B X (P1 Buttons 1/2/3; on the 3rd-era
--                                 mixes B is the left menu button, X the right one)
--   <t> hold <keys> / <t> release <keys>
--   <t> snap                      snapshot
--   <t> dump <name>               write main RAM (4 MB, 0x80000000) to $DDR3_OUT/<name>.bin
--   <t> poke <hexaddr> <8|16|32> <hexval>
--   <t> tap <hexstart> <hexend>   from now on, print each CPU write into the range with its PC
--   <t> bps <hexaddr> [reg]        breakpoint that logs the 32 bytes at reg (default a0; a string)
--   <t> wp|rp <hexaddr> [len] / <t> bp <hexaddr>   debugger write/read watchpoint or breakpoint,
--                                 logged to error.log (needs mame3.py run --debug)
--   <t> exit
--   A line "every <s>" takes a snapshot every s seconds; "watch <hexaddr> <8|16|32> [name]" prints
--   each change of that RAM value as "ddr3: watch t=<s> <name>=<old>-><new>".
--   "pokeall <hexaddr> <8|16|32> <hexval>" writes the value on every frame.
-- DDR3_TEST_HOLD: hold TEST for the first N s (resets the RTC/backup on these games).
-- Times are emulated seconds since power-on.
local P = manager.machine.ioport.ports
P[":IN1"].fields["Start Up Device"].user_value = 0       -- 0 = Flash ROM (DIPSW4 ON)
local test = P[":IN3"].fields["Service Mode"]
local F = {
  L = P[":STAGE"].fields["P1 Left"], D = P[":STAGE"].fields["P1 Down"],
  U = P[":STAGE"].fields["P1 Up"], R = P[":STAGE"].fields["P1 Right"],
  l = P[":STAGE"].fields["P2 Left"], d = P[":STAGE"].fields["P2 Down"],
  u = P[":STAGE"].fields["P2 Up"], r = P[":STAGE"].fields["P2 Right"],
  S = P[":IN2"].fields["1 Player Start"], s = P[":IN2"].fields["2 Players Start"],
  A = P[":IN2"].fields["P1 Button 1"], B = P[":IN2"].fields["P1 Button 2"], X = P[":IN2"].fields["P1 Button 3"],
  C = P[":IN1"].fields["Coin 1"],
}
local mem = manager.machine.devices[":maincpu"].spaces["program"]
local out = os.getenv("DDR3_OUT") or "."
local hold_until = tonumber(os.getenv("DDR3_TEST_HOLD") or "0")
local acts, watches, pokeall = {}, {}, {}
local every = 0
local function rd(a, w) if w == 8 then return mem:read_u8(a) elseif w == 16 then return mem:read_u16(a) end return mem:read_u32(a) end
local function wr(a, w, v) if w == 8 then mem:write_u8(a, v) elseif w == 16 then mem:write_u16(a, v) else mem:write_u32(a, v) end end
for line in io.lines(os.getenv("DDR3_SEQ")) do
  line = line:gsub("#.*", "")
  local w = {}
  for x in line:gmatch("%S+") do table.insert(w, x) end
  if #w > 0 then
    if w[1] == "every" then every = tonumber(w[2])
    elseif w[1] == "watch" then
      table.insert(watches, {a = tonumber(w[2], 16), w = tonumber(w[3]), name = w[4] or w[2], v = nil})
    elseif w[1] == "pokeall" then
      table.insert(pokeall, {a = tonumber(w[2], 16), w = tonumber(w[3]), v = tonumber(w[4], 16)})
    else
      table.insert(acts, {t = tonumber(w[1]), op = w[2], a = w[3], b = w[4], c = w[5]})
    end
  end
end
table.sort(acts, function(x, y) return x.t < y.t end)
local releases = {}
local taps = {}
-- "<t> tap <hexstart> <hexend>": from time t, print every CPU write into [start, end] with the PC
local function tap(a, b)
  local cpu = manager.machine.devices[":maincpu"]
  local s, e = tonumber(a, 16), tonumber(b, 16)
  local h = mem:install_write_tap(s & ~3, e | 3, "ddr3tap" .. a, function(off, data, mask)
    print(string.format("ddr3: tap t=%.2f pc=%08x addr=%08x data=%08x mask=%08x",
      manager.machine.time:as_double(), cpu.state["PC"].value, off, data, mask))
    return data
  end)
  table.insert(taps, h)
end
local nextshot = every > 0 and every or 1e9
local held = false
local function keys(s, v) for ch in s:gmatch(".") do F[ch]:set_value(v) end end
emu.register_frame_done(function()
  local t = manager.machine.time:as_double()
  if hold_until > 0 and t < hold_until and not held then test:set_value(1); held = true end
  if held and t >= hold_until then test:set_value(0); held = false end
  for i = #releases, 1, -1 do
    if t >= releases[i].t then keys(releases[i].k, 0); table.remove(releases, i) end
  end
  for _, p in ipairs(pokeall) do wr(p.a, p.w, p.v) end
  for _, w in ipairs(watches) do
    if w.skip then goto continue end
    local v = rd(w.a, w.w)
    if v ~= w.v then
      print(string.format("ddr3: watch t=%.2f %s=%s->%x", t, w.name, w.v and string.format("%x", w.v) or "-", v))
      w.v = v
    end
    ::continue::
  end
  while #acts > 0 and t >= acts[1].t do
    local a = table.remove(acts, 1)
    if a.op == "coin" then keys("C", 1); table.insert(releases, {t = t + 0.15, k = "C"})
    elseif a.op == "press" then keys(a.a, 1); table.insert(releases, {t = t + tonumber(a.b or "0.15"), k = a.a})
    elseif a.op == "hold" then keys(a.a, 1)
    elseif a.op == "release" then keys(a.a, 0)
    elseif a.op == "snap" then manager.machine.video:snapshot()
    elseif a.op == "dump" then
      local f = io.open(out .. "/" .. a.a .. ".bin", "wb")
      f:write(mem:read_range(0x80000000, 0x803fffff, 8)); f:close()
      print(string.format("ddr3: dump %s t=%.2f", a.a, t))
    elseif a.op == "poke" then wr(tonumber(a.a, 16), tonumber(a.b), tonumber(a.c, 16))
      print(string.format("ddr3: poke %s t=%.2f", a.a, t))
    elseif a.op == "tap" then tap(a.a, a.b)
    elseif a.op == "wp" or a.op == "rp" or a.op == "bp" or a.op == "bps" then
      -- needs MAME's -debug (mame3.py run --debug); hits go to error.log via logerror
      local cpu = manager.machine.devices[":maincpu"]
      if a.op == "bps" then
        local r = a.b or "a0"
        cpu.debug:bpset(tonumber(a.a, 16), "1", 'logerror "ddr3 bps pc=%08x ra=%08x a0=%08x s=%08x %08x %08x %08x %08x %08x %08x %08x\\n",pc,ra,' .. r ..
          ',d@(' .. r .. '),d@(' .. r .. '+4),d@(' .. r .. '+8),d@(' .. r .. '+c),d@(' .. r .. '+10),d@(' .. r .. '+14),d@(' .. r .. '+18),d@(' .. r .. '+1c); g')
      elseif a.op == "bp" then
        cpu.debug:bpset(tonumber(a.a, 16), "1", 'logerror "ddr3 bp pc=%08x ra=%08x a0=%08x a1=%08x v0=%08x\\n",pc,ra,a0,a1,v0; g')
      else
        cpu.debug:wpset(mem, a.op == "wp" and "w" or "r", tonumber(a.a, 16), tonumber(a.b or "1"), "1",
          'logerror "ddr3 ' .. a.op .. ' pc=%08x addr=%08x data=%08x\\n",pc,wpaddr,wpdata; g')
      end
    elseif a.op == "exit" then manager.machine:exit() return
    end
    print(string.format("ddr3: %s %s t=%.2f", a.op, a.a or "", t))
  end
  if t >= nextshot then manager.machine.video:snapshot(); nextshot = nextshot + every end
end, "ddr3_seq")
