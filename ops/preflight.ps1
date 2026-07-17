param(
  [string]$ApiBase = "http://localhost:18000"
)

Write-Host "Checking backend health..."
Invoke-RestMethod -Uri "$ApiBase/health" | ConvertTo-Json
Write-Host "Checking backend readiness..."
Invoke-RestMethod -Uri "$ApiBase/ready" | ConvertTo-Json
Write-Host "Checking metrics endpoint..."
(Invoke-WebRequest -Uri "$ApiBase/metrics").StatusCode
