python -m http.server 8000


$listener = [System.Net.HttpListener]::new()
$listener.Prefixes.Add("http://localhost:8000/")
$listener.Start()

Write-Host "Server running at http://localhost:8000"
Write-Host "Press Ctrl+C to stop"

while ($listener.IsListening) {
    $context = $listener.GetContext()
    $path = $context.Request.Url.LocalPath.TrimStart('/')

    if ([string]::IsNullOrWhiteSpace($path)) {
        $path = "index.html"
    }

    $file = Join-Path (Get-Location) $path

    if (Test-Path $file -PathType Leaf) {
        $bytes = [System.IO.File]::ReadAllBytes($file)
        $context.Response.StatusCode = 200
        $context.Response.ContentLength64 = $bytes.Length
        $context.Response.OutputStream.Write($bytes, 0, $bytes.Length)
    }
    else {
        $context.Response.StatusCode = 404
    }

    $context.Response.Close()
}


python -m http.server 8080 --directory "D:\Projects\MyWebsite" --bind 127.0.0.1


# Check available options
python -m http.server --help

# Use port 9000
python -m http.server 9000 --directory "D:\Shared"

# Serve locally only
python -m http.server 8080 --directory "D:\Shared" --bind 127.0.0.1

# Stop server
# Press CTRL + C