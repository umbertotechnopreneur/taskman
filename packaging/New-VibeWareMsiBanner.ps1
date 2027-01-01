# Copyright (c) 2026 Umberto Giacobbi. SPDX-License-Identifier: MIT
<# Draw an installer header at twice its logical resolution. #>
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$IconPath,
    [Parameter(Mandatory)][string]$OutputPath,
    [Parameter(Mandatory)][string]$ProductName,
    [switch]$Cards,
    [switch]$Body,
    [switch]$Notice
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
. (Join-Path $PSScriptRoot 'InstallerHeader.ps1')
if ($Cards -or $Body -or $Notice) {
    $height = if ($Notice) { 224 } else { 280 }
    $canvas = [Drawing.Bitmap]::new(900, $height, [Drawing.Imaging.PixelFormat]::Format24bppRgb)
    $graphics = [Drawing.Graphics]::FromImage($canvas)
    $brushes = @()
    try {
        $graphics.Clear([Drawing.Color]::White)
        $graphics.SmoothingMode = [Drawing.Drawing2D.SmoothingMode]::AntiAlias
        if ($Cards) { $graphics.TranslateTransform(0, 19) }
        for ($i = 0; $Cards -and $i -lt 2; $i++) {
            $left = 38 + 428 * $i
            $iconBrush = [Drawing.SolidBrush]::new([Drawing.ColorTranslator]::FromHtml($(if ($i -eq 0) { '#1B405D' } else { '#A22F35' })))
            $brushes += $iconBrush
            $iconFont = [Drawing.Font]::new('Segoe MDL2 Assets', 38, [Drawing.FontStyle]::Regular, [Drawing.GraphicsUnit]::Pixel)
            try { $graphics.DrawString([string][char]$(if ($i -eq 0) { 0xE90F } else { 0xE74D }), $iconFont, $iconBrush, [single]($left + 10), [single]65) } finally { $iconFont.Dispose() }
        }
        if ($Notice) {
            $squares = @('#F35325', '#81BC06', '#05A6F0', '#FFBA08')
            for ($j = 0; $j -lt 4; $j++) {
                $square = [Drawing.SolidBrush]::new([Drawing.ColorTranslator]::FromHtml($squares[$j]))
                $brushes += $square
                $graphics.FillRectangle($square, (68 + 27 * ($j % 2)), (86 + 27 * [Math]::Floor($j / 2)), 24, 24)
            }
        }
        $canvas.Save([IO.Path]::GetFullPath($OutputPath), [Drawing.Imaging.ImageFormat]::Bmp)
    } finally {
        foreach ($brush in $brushes) { $brush.Dispose() }
        $graphics.Dispose()
        $canvas.Dispose()
    }
    return
}
$icon = [Drawing.Icon]::new((Resolve-Path -LiteralPath $IconPath).ProviderPath, 128, 128)
$logo = $icon.ToBitmap()
$canvas = [Drawing.Bitmap]::new(900, 146, [Drawing.Imaging.PixelFormat]::Format24bppRgb)
$graphics = [Drawing.Graphics]::FromImage($canvas)
try {
    Draw-InstallerHeader -Graphics $graphics -ProductName $ProductName -Width 900 -Height 146
    $graphics.InterpolationMode = [Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $graphics.SmoothingMode = [Drawing.Drawing2D.SmoothingMode]::AntiAlias
    # The clock artwork has a larger transparent inset than the two slider icons.
    $extent = if ($ProductName -eq 'AI Meter') { 122.0 } else { 106.0 }
    $scale = [Math]::Min($extent / $logo.Width, $extent / $logo.Height)
    $width = [single]($logo.Width * $scale)
    $height = [single]($logo.Height * $scale)
    $left = [single](32 + (96 - $width) / 2)
    $top = [single](26 + (96 - $height) / 2)
    $graphics.DrawImage($logo, [Drawing.RectangleF]::new($left, $top, $width, $height))
    $canvas.Save([IO.Path]::GetFullPath($OutputPath), [Drawing.Imaging.ImageFormat]::Bmp)
} finally {
    $graphics.Dispose()
    $canvas.Dispose()
    $logo.Dispose()
    $icon.Dispose()
}
