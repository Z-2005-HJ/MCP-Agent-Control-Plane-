param(
  [string]$ApiBase = "http://localhost:18000",
  [string]$AdminEmail = "admin@example.com",
  [string]$AdminPassword
)

if (-not $AdminPassword) {
  throw "AdminPassword is required. Pass the bootstrap admin password from your environment."
}

$login = Invoke-RestMethod -Method Post -Uri "$ApiBase/auth/login" -ContentType "application/json" -Body (@{
  email = $AdminEmail
  password = $AdminPassword
} | ConvertTo-Json)

$headers = @{ Authorization = "Bearer $($login.access_token)" }
Invoke-RestMethod -Uri "$ApiBase/auth/me" -Headers $headers | ConvertTo-Json
Invoke-RestMethod -Uri "$ApiBase/ops/status" -Headers $headers | ConvertTo-Json
