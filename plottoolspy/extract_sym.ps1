param (
    [string]$InputFile
)

if (-not $InputFile) {
    Write-Host "please provide input file. Expecting '6b' bands input file." -ForegroundColor Cyan
    exit
}

if (-not (Test-Path $InputFile)) {
    Write-Host "Error: File '$InputFile' not found." -ForegroundColor Red
    exit
}

# Extracts numbers, shows them, and saves to coordinates.txt
Select-String -Path $InputFile -Pattern "high-symmetry point:" | ForEach-Object {
    if ($_.Line -match "x coordinate\s+([\d\.-]+)") {
        $matches[1]
    }
} | Tee-Object -FilePath "extract_sym-coordinates.txt"
