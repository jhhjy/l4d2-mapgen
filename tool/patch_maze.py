from pathlib import Path

p = Path("tool/make_maze_alone.py")
s = p.read_text(encoding="utf8")
a = s.index('timer = Entity(vmf, {"classname": "logic_timer"')
b = s.index('# 起点武器', a)
new = '''timer_a = Entity(vmf, {"classname": "logic_timer", "targetname": "maze_timer_a", "StartDisabled": "0", "RefireTime": "6", "UseRandomTime": "0"})
timer_b = Entity(vmf, {"classname": "logic_timer", "targetname": "maze_timer_b", "StartDisabled": "3", "RefireTime": "9", "UseRandomTime": "0"})
vmf.add_ent(timer_a); vmf.add_ent(timer_b)
for k, ent in enumerate(movers):
    (timer_a if k % 2 == 0 else timer_b).add_out(Output("OnTimer", ent, "Toggle", "", 0))
timer_a.add_out(Output("OnTimer", probe, "Command", "echo MAZE_TIMER_A", 0))
timer_b.add_out(Output("OnTimer", probe, "Command", "echo MAZE_TIMER_B", 0))
for k, ent in enumerate(movers):
    ent.add_out(Output("OnOpen", probe, "Command", f"echo MAZE_DOOR_OPEN_{k}", 0))
    ent.add_out(Output("OnClose", probe, "Command", f"echo MAZE_DOOR_CLOSE_{k}", 0))

timer_s = Entity(vmf, {"classname": "logic_timer", "targetname": "maze_timer_slider", "StartDisabled": "1", "RefireTime": "11", "UseRandomTime": "0"})
vmf.add_ent(timer_s)
for s, (kind, i, j) in enumerate(cands[8:10]):
    if kind == "v":
        bx = X0 + (i + 1) * CELL
        by = Y0 + j * CELL + 12
        lo = (bx - 14, by, 0); hi = (bx + 14, by + CELL - 24, H)
        org = (bx, by, 0)
    else:
        bx = X0 + i * CELL + 12
        by = Y0 + (j + 1) * CELL
        lo = (bx, by - 14, 0); hi = (bx + CELL - 24, by + 14, H)
        org = (bx, by, 0)
    panel = vmf.make_prism(Vec(*lo), Vec(*hi), METAL).solid
    sdoor = Entity(vmf, {"classname": "func_door", "targetname": f"maze_slider_{s}", "origin": f"{org[0]} {org[1]} {org[2]}", "angles": "0 0 0", "speed": "42", "wait": "4", "distance": "170", "spawnflags": "0"}, solids=[panel])
    vmf.add_ent(sdoor)
    timer_s.add_out(Output("OnTimer", sdoor, "Toggle", "", 0))
    sdoor.add_out(Output("OnOpen", probe, "Command", f"echo MAZE_SLIDER_OPEN_{s}", 0))
    sdoor.add_out(Output("OnClose", probe, "Command", f"echo MAZE_SLIDER_CLOSE_{s}", 0))
    vmf.create_ent("light", origin=f"{org[0]} {org[1]} {H - 50}", _light="255 30 20 420", _distance="700")

'''
s = s[:a] + new + s[b:]
p.write_text(s, encoding="utf8")
print("timers rewritten")
