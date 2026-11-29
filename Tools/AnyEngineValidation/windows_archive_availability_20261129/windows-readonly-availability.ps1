$ErrorActionPreference = 'Stop'
$winCheckPaths = @('C:\Users', 'C:\Users\DAVID', 'C:\Users\DAVID\Code')
$winCheckRows = @()
foreach ($winCheckPath in $winCheckPaths) {
    $winCheckItem = Get-Item -LiteralPath $winCheckPath -Force -ErrorAction Stop
    if (-not $winCheckItem.PSIsContainer) { throw 'Expected an existing directory' }
    if (($winCheckItem.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw 'Known path component is a reparse point' }
    $winCheckRows += [ordered]@{
        path = $winCheckItem.FullName
        isDirectory = $winCheckItem.PSIsContainer
        attributes = [string]$winCheckItem.Attributes
        lastWriteUtc = $winCheckItem.LastWriteTimeUtc.ToString('o')
    }
}
$winCheckDrive = [IO.DriveInfo]::new('C:\')
if (-not $winCheckDrive.IsReady) { throw 'C volume is not ready' }
[ordered]@{
    schema = 'pinkha-existing-windows-archive-availability-v1'
    observedUtc = [DateTime]::UtcNow.ToString('o')
    machine = [Environment]::MachineName
    identity = [Security.Principal.WindowsIdentity]::GetCurrent().Name
    knownDirectory = 'C:\Users\DAVID\Code'
    directories = $winCheckRows
    drive = [ordered]@{
        name = $winCheckDrive.Name
        driveType = [string]$winCheckDrive.DriveType
        filesystem = $winCheckDrive.DriveFormat
        totalBytes = $winCheckDrive.TotalSize.ToString()
        availableBytes = $winCheckDrive.AvailableFreeSpace.ToString()
        totalFreeBytes = $winCheckDrive.TotalFreeSpace.ToString()
    }
    filePayloadsRead = 0
    writesRequested = 0
    transfersRequested = 0
    deletionRequested = 0
    writeabilityTested = $false
} | ConvertTo-Json -Depth 6 -Compress