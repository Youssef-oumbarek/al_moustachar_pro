param([Parameter(Mandatory)][string]$InputFile, [Parameter(Mandatory)][string]$OutputFile)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
$voice = New-Object System.Speech.Synthesis.SpeechSynthesizer
try {
  $french = $voice.GetInstalledVoices() | Where-Object { $_.Enabled -and $_.VoiceInfo.Culture.Name -eq 'fr-FR' } | Select-Object -First 1
  if (-not $french) { throw 'No French Windows voice installed.' }
  $voice.SelectVoice($french.VoiceInfo.Name)
  $voice.Rate = -1
  $voice.SetOutputToWaveFile($OutputFile)
  $voice.Speak([IO.File]::ReadAllText($InputFile, [Text.Encoding]::UTF8))
} finally { $voice.Dispose() }
