# =====================================================================
# tool/r511_rcon.ps1 —— 极简 Source RCON 客户端（无键盘注入的备选控制通道）
# =====================================================================
# 为什么需要它：R511 实测本机合成按键被系统整体吞掉（SENDINPUT_EVENTS=0，
#   keybd_event 也无 echo），而 +nav_generate 挂命令行又早于关卡装载完成。
#   如果本地 listen server 的 RCON 可用，就能在「console 出现 Map: <图>」之后
#   由外部精确下发 sv_cheats / nav_generate / nav_save，完全不依赖窗口焦点。
#
# 协议（Source RCON，小端）：
#   int32 size | int32 id | int32 type | body(ASCII, 以两个 0 字节结尾)
#   size 不含自身 4 字节；type: 3=SERVERDATA_AUTH, 2=SERVERDATA_EXECCOMMAND
#   认证成功返回 type=2 且 id 相同；失败返回 id=-1
#
# 用法（自检连通性，不会动游戏文件）：
#   & tool\r511_rcon.ps1 -Password dshnav -Command "status"
# =====================================================================
[CmdletBinding()]
param(
    [string]$Server = '127.0.0.1',
    [int]$Port = 27015,
    [Parameter(Mandatory = $true)][string]$Password,
    # 要执行的命令行；多条用分号分隔由引擎自己拆
    [string]$Command = 'status',
    # 等响应的秒数
    [int]$TimeoutSec = 8
)

$ErrorActionPreference = 'Stop'

# 把一段文本打包成 RCON 包
function New-RconPacket {
    param([int]$Id, [int]$Type, [string]$Body)
    $bodyBytes = [System.Text.Encoding]::ASCII.GetBytes($Body)
    $ms = New-Object System.IO.MemoryStream
    $bw = New-Object System.IO.BinaryWriter($ms)
    $bw.Write([int32](4 + 4 + $bodyBytes.Length + 2))  # size 字段：id+type+body+两个 0
    $bw.Write([int32]$Id)
    $bw.Write([int32]$Type)
    $bw.Write($bodyBytes)
    $bw.Write([byte]0)
    $bw.Write([byte]0)
    $bw.Flush()
    return $ms.ToArray()
}

# 读一个完整 RCON 包（先读 4 字节长度，再读剩余）
function Read-RconPacket {
    param([System.Net.Sockets.TcpClient]$Client, [int]$TimeoutSec = 8)
    $stream = $Client.GetStream()
    $Client.ReceiveTimeout = $TimeoutSec * 1000
    $sizeBuf = New-Object byte[] 4
    $read = 0
    while ($read -lt 4) {
        $n = $stream.Read($sizeBuf, $read, 4 - $read)
        if ($n -le 0) { throw 'RCON：对端关闭连接' }
        $read += $n
    }
    $size = [BitConverter]::ToInt32($sizeBuf, 0)
    if ($size -lt 10 -or $size -gt 8192) { throw ("RCON：包长度异常 {0}" -f $size) }
    $buf = New-Object byte[] $size
    $read = 0
    while ($read -lt $size) {
        $n = $stream.Read($buf, $read, $size - $read)
        if ($n -le 0) { throw 'RCON：读包体时对端关闭' }
        $read += $n
    }
    $id = [BitConverter]::ToInt32($buf, 0)
    $type = [BitConverter]::ToInt32($buf, 4)
    $bodyLen = $size - 10
    $body = if ($bodyLen -gt 0) { [System.Text.Encoding]::ASCII.GetString($buf, 8, $bodyLen) } else { '' }
    return [pscustomobject]@{ Id = $id; Type = $type; Body = $body }
}

$client = New-Object System.Net.Sockets.TcpClient
try {
    $client.Connect($Server, $Port)
    $stream = $client.GetStream()
    # 先认证
    $authPacket = New-RconPacket -Id 1 -Type 3 -Body $Password
    $stream.Write($authPacket, 0, $authPacket.Length)
    $authResp = Read-RconPacket -Client $client -TimeoutSec $TimeoutSec
    if ($authResp.Id -eq -1 -or $authResp.Type -ne 2) {
        throw 'RCON 认证失败（rcon_password 不对，或服务端禁用了 rcon）'
    }
    "RCON_AUTH=OK"
    # 再执行命令
    $cmdPacket = New-RconPacket -Id 2 -Type 2 -Body $Command
    $stream.Write($cmdPacket, 0, $cmdPacket.Length)
    $resp = Read-RconPacket -Client $client -TimeoutSec $TimeoutSec
    "RCON_ID=$($resp.Id) TYPE=$($resp.Type)"
    "RCON_BODY_BEGIN"
    $resp.Body
    "RCON_BODY_END"
} finally {
    $client.Close()
}
