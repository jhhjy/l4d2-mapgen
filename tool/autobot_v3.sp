#include <sourcemod>
#include <sdktools>

public Plugin myinfo = {
  name = "autobot",
  author = "dsh",
  description = "automated player waypoint driver",
  version = "3",
  url = ""
};

float g_WP[6][3] = {
  {0.0, -180.0, 16.0},
  {0.0, -100.0, 16.0},
  {-20.0, -80.0, 16.0},
  {0.0, 0.0, 16.0},
  {0.0, 0.0, 176.0},
  {0.0, -100.0, 16.0}
};
int g_idx = 0;
int g_use = 0;
Handle g_tick = null;
Handle g_wait = null;

public void OnMapStart() {
  if (g_tick != null) { KillTimer(g_tick); g_tick = null; }
  if (g_wait != null) { KillTimer(g_wait); g_wait = null; }
  LogMessage("autobot loaded");
  ServerCommand("sv_cheats 1");
  ServerCommand("sv_pausable 0");
  ConVar cv = FindConVar("sv_pausable");
  if (cv != null) SetConVarInt(cv, 0);
  g_wait = CreateTimer(1.0, WaitPlayer, _, TIMER_REPEAT);
}

public Action WaitPlayer(Handle t) {
  int c = 0;
  for (int i = 1; i <= MaxClients; i++) {
    if (IsClientInGame(i) && !IsFakeClient(i) && IsPlayerAlive(i)) { c = i; break; }
  }
  if (c == 0) return Plugin_Continue;
  LogMessage("autobot found player %d", c);
  ServerCommand("unpause");
  for (int i = 1; i <= MaxClients; i++) if (IsClientInGame(i)) ClientCommand(i, "unpause");
  g_idx = 0; g_use = 0;
  g_tick = CreateTimer(0.5, Tick, _, TIMER_REPEAT);
  return Plugin_Stop;
}

public Action Tick(Handle t) {
  int c = 0;
  for (int i = 1; i <= MaxClients; i++) {
    if (IsClientInGame(i) && !IsFakeClient(i) && IsPlayerAlive(i)) { c = i; break; }
  }
  if (c == 0) return Plugin_Continue;
  if (g_idx >= 6) { LogMessage("autobot done"); return Plugin_Stop; }

  float p[3]; GetClientAbsOrigin(c, p);
  float target[3]; target[0] = g_WP[g_idx][0]; target[1] = g_WP[g_idx][1]; target[2] = g_WP[g_idx][2];
  float d = GetVectorDistance(p, target);
  LogMessage("autobot player %.1f %.1f %.1f idx %d d %.1f", p[0], p[1], p[2], g_idx, d);
  if (d < 48.0) {
    LogMessage("autobot wp %d at %.1f %.1f %.1f", g_idx, p[0], p[1], p[2]);
    g_idx++;
    return Plugin_Continue;
  }

  float dir[3]; dir[0] = target[0] - p[0]; dir[1] = target[1] - p[1]; dir[2] = 0.0;
  float len = GetVectorLength(dir);
  if (len > 0.1) { dir[0] /= len; dir[1] /= len; }
  float np[3]; np[0] = p[0] + dir[0] * 48.0; np[1] = p[1] + dir[1] * 48.0; np[2] = target[2];
  TeleportEntity(c, np, NULL_VECTOR, NULL_VECTOR);

  if (g_idx == 2 && g_use == 0) {
    ClientCommand(c, "+use");
    g_use = 1;
    LogMessage("autobot use at %.1f %.1f %.1f", p[0], p[1], p[2]);
  } else if (g_use == 1) {
    ClientCommand(c, "-use");
    g_use = 2;
  }
  return Plugin_Continue;
}
