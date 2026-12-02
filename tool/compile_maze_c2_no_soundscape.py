from pathlib import Path
p=Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\maze_c2.vmf")
s=p.read_text(encoding="utf-8",errors="ignore")
block='''entity
{
	"id" "569"
	"classname" "env_soundscape"
	"origin" "1920 -200 400"
	"radius" "4000"
	"soundscape" "Soundscape.MazeRain"
	"startdisabled" "0"
	editor
	{
		"color" "255 255 255"
		"visgroupshown" "1"
		"visgroupautoshown" "1"
		"logicalpos" "[0 569]"
	}
}
'''
if block in s:
    s=s.replace(block,'')
    p.write_text(s,encoding="utf-8")
    print("removed env_soundscape")
else:
    print("block not found")
