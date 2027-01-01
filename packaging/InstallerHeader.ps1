# Copyright (c) 2026 Umberto Giacobbi. SPDX-License-Identifier: MIT
<#
.SYNOPSIS
Draws a product-specific installer header without text or a logo.
.DESCRIPTION
The caller supplies a graphics surface and dimensions in its current coordinate
system. The artwork stays on the right and uses the selected product palette.
#>
function Draw-InstallerHeader {
    [CmdletBinding()]
    param(
        [Parameter(Mandatory)][Drawing.Graphics]$Graphics,
        [Parameter(Mandatory)][ValidateNotNullOrEmpty()][string]$ProductName,
        [Parameter(Mandatory)][ValidateRange(1,10000)][single]$Width,
        [Parameter(Mandatory)][ValidateRange(1,10000)][single]$Height,
        [switch]$Dark
    )

    $palettes = @{
        'AI Meter' = @('#DEF3FF', '#C6E9FC', '#8CCFF3')
        'Nostalgia' = @('#EEE5FA', '#E4D7F5', '#D4BCF0')
        'Studio Controls' = @('#E5E2FF', '#DBD5FA', '#C8BDF3')
    }
    $darkPalettes = @{
        'AI Meter' = @('#1B303E', '#203D50', '#315D77')
        'Nostalgia' = @('#302440', '#3A2A50', '#58406F')
        'Studio Controls' = @('#282343', '#332D52', '#4B426D')
    }
    $palettes['TermalRight VibeWare'] = @('#E4EDF2', '#D8E7EF', '#A2BECE')
    $palettes['VoiceDucker'] = @('#E7E6FA', '#DAD7F7', '#B8AEEC')
    $palettes['UlanziDeck'] = @('#DCF2EE', '#CCE8E3', '#A2D5CB')
    $palettes['HoldMyTimezone'] = @('#E1EDFA', '#D3E4FB', '#A9CAE9')
    $darkPalettes['TermalRight VibeWare'] = @('#202D35', '#2B3C45', '#456373')
    $darkPalettes['VoiceDucker'] = @('#292542', '#353050', '#524976')
    $palettes['RAM TaskMan'] = @('#DFEEF4', '#CEEBF5', '#A2CCD9')
    $palettes['MarkVibe'] = @('#E5EAFB', '#D9E1F8', '#AFBCE9')
    $palette = if ($Dark) { $darkPalettes[$ProductName] } else { $palettes[$ProductName] }
    if (!$palette) {
        $palettes['RAM TaskMan'] = @('#DFEEF4', '#CEEBF5', '#A2CCD9')
    $palettes['MarkVibe'] = @('#E5EAFB', '#D9E1F8', '#AFBCE9')
    $palette = if ($Dark) { @('#263144', '#303E54', '#475D76') } else { @('#E5EEF8', '#D9E7F6', '#B6CCE4') }
    }
    $background = [Drawing.ColorTranslator]::FromHtml($palette[0])
    $gradientEnd = [Drawing.ColorTranslator]::FromHtml($palette[1])
    $accent = [Drawing.ColorTranslator]::FromHtml($palette[2])
    $Graphics.SmoothingMode = [Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $Graphics.Clear($background)
    $gradientStart = [single]($Width * 0.81)
    $gradientRect = [Drawing.RectangleF]::new($gradientStart, 0, [single]($Width - $gradientStart), $Height)
    $gradient = [Drawing.Drawing2D.LinearGradientBrush]::new($gradientRect, $background, $gradientEnd, 0)
    try { $Graphics.FillRectangle($gradient, $gradientRect) } finally { $gradient.Dispose() }

    $strokeWidth = [single][Math]::Max(3, $Height * 0.18)
    if ($ProductName -eq 'AI Meter') {
        $pen = [Drawing.Pen]::new($accent, $strokeWidth)
        try {
            $pen.StartCap = [Drawing.Drawing2D.LineCap]::Round
            $pen.EndCap = [Drawing.Drawing2D.LineCap]::Round
            $Graphics.DrawArc($pen, [single]($Width * 0.79), [single]($Height * 0.13),
                [single]($Width * 0.36), [single]($Height * 1.80), 205, 155)
        } finally { $pen.Dispose() }
        return
    }

    if ($ProductName -eq 'Nostalgia') {
        $line = [Drawing.Pen]::new($accent, [single]($Height * 0.11))
        $circleColors = if ($Dark) { @('#719EAD', '#AA85C4', '#CF9A8C') } else { @('#C6F6F3', '#E8DAFD', '#FFE0D7') }
        try {
            $line.StartCap = [Drawing.Drawing2D.LineCap]::Round
            $line.EndCap = [Drawing.Drawing2D.LineCap]::Round
            for ($index = 0; $index -lt 3; $index++) {
                $y = [single]($Height * (0.28 + $index * 0.24))
                $Graphics.DrawLine($line, [single]($Width * 0.81), $y, [single]($Width * 0.975), $y)
                $circle = [Drawing.SolidBrush]::new([Drawing.ColorTranslator]::FromHtml($circleColors[$index]))
                try {
                    $diameter = [single]($Height * 0.17)
                    $center = [single]($Width * @(0.935, 0.855, 0.945)[$index])
                    $Graphics.FillEllipse($circle, [single]($center - $diameter / 2),
                        [single]($y - $diameter / 2), $diameter, $diameter)
                } finally { $circle.Dispose() }
            }
        } finally { $line.Dispose() }
        return
    }

    $rail = [Drawing.Pen]::new($accent, [single]($Height * 0.10))
    $thumb = [Drawing.SolidBrush]::new([Drawing.ColorTranslator]::FromHtml($(if ($Dark) { '#76679B' } else { '#EEE8FF' })))
    try {
        $rail.StartCap = [Drawing.Drawing2D.LineCap]::Round
        $rail.EndCap = [Drawing.Drawing2D.LineCap]::Round
        for ($index = 0; $index -lt 3; $index++) {
            $x = [single]($Width * (0.84 + $index * 0.06))
            $Graphics.DrawLine($rail, $x, [single]($Height * 0.15), $x, [single]($Height * 0.90))
            $thumbWidth = [single]($Width * 0.028)
            $thumbHeight = [single]($Height * 0.18)
            $y = [single]($Height * @(0.38, 0.58, 0.27)[$index])
            $Graphics.FillRectangle($thumb, [single]($x - $thumbWidth / 2), $y, $thumbWidth, $thumbHeight)
        }
    } finally {
        $rail.Dispose()
        $thumb.Dispose()
    }
}
