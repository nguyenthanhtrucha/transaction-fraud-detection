param(
    [Parameter(Mandatory=$true)][string]$DocumentPath
)

$ErrorActionPreference = 'Stop'

function Get-ParagraphText($paragraph) {
    return (($paragraph.Range.Text -replace [char]13, '' -replace [char]7, '').Trim())
}

function Find-ParagraphExact($document, [string]$text) {
    foreach ($paragraph in $document.Paragraphs) {
        if ((Get-ParagraphText $paragraph) -eq $text) {
            return $paragraph
        }
    }
    throw "Paragraph not found: $text"
}

function Find-ParagraphContaining($document, [string]$text) {
    foreach ($paragraph in $document.Paragraphs) {
        if ((Get-ParagraphText $paragraph).Contains($text)) {
            return $paragraph
        }
    }
    throw "Paragraph containing text not found: $text"
}

function Replace-MarkerWithField($document, [string]$marker, [string]$fieldCode) {
    $paragraph = Find-ParagraphExact $document $marker
    $range = $paragraph.Range.Duplicate
    $range.End = $range.End - 1
    $range.Text = ''
    $field = $document.Fields.Add($range, -1, $fieldCode, $false)
    $field.Update() | Out-Null
}

function Replace-WithEquation($document, [string]$tag, [string]$linearEquation) {
    $paragraph = Find-ParagraphContaining $document $tag
    $range = $paragraph.Range.Duplicate
    $range.End = $range.End - 1
    $range.Text = $linearEquation
    $range.Font.Name = 'Cambria Math'
    $range.Font.Size = 13
    $document.OMaths.Add($range) | Out-Null
    $range.OMaths.BuildUp()
    $paragraph.Alignment = 1
    $paragraph.SpaceBefore = 6
    $paragraph.SpaceAfter = 6
}

$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
    $doc = $word.Documents.Open($DocumentPath, $false, $false)
    try {
        Replace-MarkerWithField $doc '[[TOC_MAIN]]' 'TOC \o "1-3" \h \z \u'
        Replace-MarkerWithField $doc '[[TOC_FIGURES]]' 'TOC \h \z \t "Figure Caption,1"'
        Replace-MarkerWithField $doc '[[TOC_TABLES]]' 'TOC \h \z \t "Table Caption,1"'

        Replace-WithEquation $doc '\tag{2.1}' 'c_i=min(1,w_i×g_i)#(2.1)'
        Replace-WithEquation $doc '\tag{2.2}' 'S=100×min(1,m[1-∏_(i∈M)(1-c_i)])#(2.2)'

        foreach ($toc in $doc.TablesOfContents) {
            $toc.Update()
        }
        $doc.Fields.Update() | Out-Null
        $doc.Repaginate()
        foreach ($toc in $doc.TablesOfContents) {
            $toc.UpdatePageNumbers()
        }
        $doc.Save()
    }
    finally {
        $doc.Close($false)
    }
}
finally {
    $word.Quit()
}

Write-Output $DocumentPath
