param(
  [string]$ApiBase = "http://localhost:18000",
  [string]$AdminEmail = "admin@example.com",
  [string]$AdminPassword,
  [string]$TenantName = "Demo Tenant",
  [string]$TenantSlug = "demo"
)

if (-not $AdminPassword) {
  throw "AdminPassword is required. Pass the bootstrap admin password from your environment."
}

$login = Invoke-RestMethod -Method Post -Uri "$ApiBase/auth/login" -ContentType "application/json" -Body (@{
  email = $AdminEmail
  password = $AdminPassword
} | ConvertTo-Json)

$headers = @{ Authorization = "Bearer $($login.access_token)" }
Invoke-RestMethod -Method Post -Uri "$ApiBase/admin/tenants" -Headers $headers -ContentType "application/json" -Body (@{
  name = $TenantName
  slug = $TenantSlug
} | ConvertTo-Json) | ConvertTo-Json
