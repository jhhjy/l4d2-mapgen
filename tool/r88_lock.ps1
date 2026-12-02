# =====================================================================
# r88_lock.ps1 —— 多会话接力用的巡逻锁（R315）
# ---------------------------------------------------------------------
# 为什么不用 Set-Content 直接写：两个会话可能在同一秒抢锁，
# “先检查再写入”存在竞态窗口。这里用 FileMode::CreateNew 原子创建，
# 只有第一个创建成功的会话拿到锁，另一个必然失败，不会双开。
#
# 用法：
#   pwsh -File tool/r88_lock.ps1 -Action Claim -Round R315
#   pwsh -File tool/r88_lock.ps1 -Action Beat      # 每完成一个子项刷新心跳
#   pwsh -File tool/r88_lock.ps1 -Action Release   # 收口必须释放
#   pwsh -File tool/r88_lock.ps1 -Action Status
#
# 退出码：0 拿到锁 / 正常；2 锁被别的会话持有（本轮应只读或直接退出）；3 异常
# =====================================================================
param(
    [ValidateSet('Claim', 'Beat', 'Release', 'Status')]
    [string]$Action = 'Status',
    [string]$Round = 'R?',
    [int]$StaleMinutes = 30,
    [string]$Workspace = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
)
$ErrorActionPreference = 'Stop'
$LockPath = Join-Path $Workspace 'reports\.r88_autopilot.lock'

# 读锁的元信息：轮次、开始时间、心跳时间
function Read-LockInfo {
    if (-not (Test-Path -LiteralPath $LockPath)) { return $null }
    $raw = (Get-Content -LiteralPath $LockPath -Raw).Trim()
    $item = Get-Item -LiteralPath $LockPath
    $beat = $item.LastWriteTime
    # 内容里带 beat 时间就优先用内容，避免复制/还原文件时 mtime 失真
    if ($raw -match 'beat=([0-9T:\-\.\+]+)') {
        try { $beat = [datetime]::Parse($matches[1]) } catch { }
    }
    [pscustomobject]@{ Raw = $raw; Beat = $beat; AgeMin = [math]::Round(((Get-Date) - $beat).TotalMinutes, 1) }
}

switch ($Action) {
    'Claim' {
        $info = Read-LockInfo
        if ($info -and $info.AgeMin -lt $StaleMinutes) {
            "CLAIM_FAIL 已被占用 age=$($info.AgeMin)min raw=$($info.Raw)"
            exit 2
        }
        if ($info) {
            # 心跳超时：判定对方已死，先删再抢，删不掉就认输
            try {
                Remove-Item -LiteralPath $LockPath -Force -ErrorAction Stop
            } catch {
                "CLAIM_FAIL 陈旧锁删不掉：$($_.Exception.Message)"
                exit 2
            }
            "STALE_TAKEOVER age=$($info.AgeMin)min"
        }
        try {
            $fs = [IO.File]::Open($LockPath, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write, [IO.FileShare]::None)
            $sw = New-Object IO.StreamWriter($fs)
            $now = Get-Date
            $sw.Write(("{0} | start {1} | host {2} | beat={3}" -f $Round, $now.ToString('yyyy-MM-dd HH:mm:ss'), $env:COMPUTERNAME, $now.ToString('o')))
            $sw.Close()
            $fs.Close()
            "CLAIM_OK round=$Round"
            exit 0
        } catch {
            # 极小概率：刚删完又被别的会话抢到
            "CLAIM_FAIL 抢锁失败：$($_.Exception.Message)"
            exit 2
        }
    }
    'Beat' {
        $info = Read-LockInfo
        if (-not $info) { "BEAT_FAIL 锁不存在"; exit 2 }
        $now = Get-Date
        # 保留原轮次与开始时间，只刷新心跳字段
        $head = ($info.Raw -split '\|')[0..1] -join '|'
        [IO.File]::WriteAllText($LockPath, ("{0} | beat={1}" -f $head, $now.ToString('o')), (New-Object System.Text.UTF8Encoding($false)))
        "BEAT_OK age_reset"
        exit 0
    }
    'Release' {
        if (Test-Path -LiteralPath $LockPath) { Remove-Item -LiteralPath $LockPath -Force }
        "RELEASE_OK"
        exit 0
    }
    'Status' {
        $info = Read-LockInfo
        if (-not $info) { "STATUS=free"; exit 0 }
        "STATUS=held age=$($info.AgeMin)min stale_threshold=$StaleMinutes min raw=$($info.Raw)"
        exit 0
    }
}
