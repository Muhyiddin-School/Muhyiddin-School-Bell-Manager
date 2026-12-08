param([Parameter(Mandatory=$true)][string]$Path,[long]$StartPositionMs=0)
Add-Type -AssemblyName PresentationCore
Add-Type -AssemblyName WindowsBase
Add-Type -TypeDefinition @"
using System;
using System.Collections.Concurrent;
using System.Threading;
public static class BellMediaCommandReader {
    public static readonly ConcurrentQueue<string> Commands = new ConcurrentQueue<string>();
    public static void Start() {
        Thread reader = new Thread(() => { string line; while ((line = Console.ReadLine()) != null) Commands.Enqueue(line); });
        reader.IsBackground = true;
        reader.Start();
    }
}
"@
$player = New-Object System.Windows.Media.MediaPlayer
$player.Volume = 1.0
$timer = New-Object System.Windows.Threading.DispatcherTimer
$timer.Interval = [TimeSpan]::FromMilliseconds(250)
$player.add_MediaOpened({
    try {
        if ($StartPositionMs -gt 0) { $player.Position = [TimeSpan]::FromMilliseconds($StartPositionMs) }
        $player.Play()
        [Console]::Out.WriteLine('READY|' + [long]$player.NaturalDuration.TimeSpan.TotalMilliseconds)
    } catch { [Console]::Out.WriteLine('ERROR|' + $_.Exception.Message.Replace("`r",' ').Replace("`n",' ')) }
})
$player.add_MediaEnded({
    [Console]::Out.WriteLine('ENDED|')
    $timer.Stop();$player.Close();[System.Windows.Threading.Dispatcher]::CurrentDispatcher.InvokeShutdown()
})
$player.add_MediaFailed({ param($sender,$eventArgs)
    $message='Windows does not have a decoder for this media file.'
    if ($eventArgs.ErrorException) { $message=$eventArgs.ErrorException.Message }
    [Console]::Out.WriteLine('ERROR|' + $message.Replace("`r",' ').Replace("`n",' '))
    $timer.Stop();$player.Close();[System.Windows.Threading.Dispatcher]::CurrentDispatcher.InvokeShutdown()
})
$timer.add_Tick({
    $command=''
    while ([BellMediaCommandReader]::Commands.TryDequeue([ref]$command)) {
        switch ($command) {
            'PAUSE' { $player.Pause() }
            'PLAY'  { $player.Play() }
            'STOP'  { $player.Stop();$player.Close();$timer.Stop();[System.Windows.Threading.Dispatcher]::CurrentDispatcher.InvokeShutdown() }
        }
    }
    if ($player.NaturalDuration.HasTimeSpan) { [Console]::Out.WriteLine('POS|' + [long]$player.Position.TotalMilliseconds) }
})
[BellMediaCommandReader]::Start()
try {
    $player.Open([Uri]::new((Resolve-Path -LiteralPath $Path).Path))
    $timer.Start()
    [System.Windows.Threading.Dispatcher]::Run()
} catch {
    [Console]::Out.WriteLine('ERROR|' + $_.Exception.Message.Replace("`r",' ').Replace("`n",' '))
}
