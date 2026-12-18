$ErrorActionPreference='Stop'
Set-Location (Join-Path $PSScriptRoot "..\..\.demo-build")
Add-Type -AssemblyName System.Speech
Add-Type -AssemblyName System.Drawing
$s=New-Object System.Speech.Synthesis.SpeechSynthesizer
$s.SelectVoice('Microsoft Zira Desktop')
$s.Rate=1
$items=Get-Content list.json -Raw | ConvertFrom-Json
function Write-FrameText($str,$x,$y,$w,$h,$size,$hex,$weight='Regular'){
 $font=[Drawing.Font]::new('Segoe UI',$size,[Drawing.FontStyle]$weight,[Drawing.GraphicsUnit]::Pixel)
 $brush=[Drawing.SolidBrush]::new([Drawing.ColorTranslator]::FromHtml($hex))
 $g.DrawString($str,$font,$brush,[Drawing.RectangleF]::new($x,$y,$w,$h))
 $brush.Dispose()
 $font.Dispose()
}
for($i=0;$i -lt $items.Count;$i++){
 $title=$items[$i][0]
 $voice=$items[$i][1]
 $s.SetOutputToWaveFile("$pwd\$i.wav")
 $s.Speak($voice.Replace('SQLite','Sequel lite').Replace('Groq','Grock'))
 $s.SetOutputToNull()
 $img=[Drawing.Image]::FromFile("$pwd\$i.png")
 $bmp=[Drawing.Bitmap]::new(1920,1080)
 $g=[Drawing.Graphics]::FromImage($bmp)
 $g.Clear([Drawing.ColorTranslator]::FromHtml('#101b30'))
 $g.TextRenderingHint='AntiAliasGridFit'
 $g.InterpolationMode='HighQualityBicubic'
 $g.FillRectangle([Drawing.Brushes]::MediumAquamarine,36,55,9,36)
 Write-FrameText 'LeadPilot' 60 45 336 66 37 '#f7fafc' Bold
 Write-FrameText ('PRODUCT DEMO    /    {0:00} of {1}' -f ($i+1),$items.Count) 32 148 380 48 21 '#71e6c1' Bold
 Write-FrameText $title 30 238 382 155 39 '#ffffff' Bold
 Write-FrameText ($voice.Replace('Lead Pilot','LeadPilot').Replace('D M','DM')) 32 403 364 542 29 '#d0dcec'
 Write-FrameText 'SIMULATED CHANNELS' 32 990 370 50 19 '#a3b8ce' Bold
 if($img.Width -lt 500){
 $g.DrawImage($img,945,34,468,1012)
 }else{
 $g.DrawImageUnscaled($img,432,90)
 }
 $bmp.Save("$pwd\f$i.png",[Drawing.Imaging.ImageFormat]::Png)
 $g.Dispose()
 $bmp.Dispose()
 $img.Dispose()
}
$s.Dispose()
Write-Output "Rendered $i frames"
