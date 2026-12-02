#include <sourcemod>
public Plugin myinfo = { name = "navgen", author = "dsh", description = "auto nav", version = "9", url = "" };
public void OnMapStart() {
  LogMessage("navgen loaded");
  ServerCommand("sv_cheats 1");
  CreateTimer(5.0, Timer_Nav);
}
public Action Timer_Nav(Handle timer) {
  LogMessage("navgen calling nav_generate");
  ServerCommand("nav_generate");
  return Plugin_Stop;
}
