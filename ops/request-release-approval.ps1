param(
  [string]$ApiBase = "http://localhost:18000",
  [string]$Token,
  [string]$ChangeType = "mcp-policy-update"
)

$headers = @{ Authorization = "Bearer $Token" }
Invoke-RestMethod -Method Post -Uri "$ApiBase/admin/config-approvals" -Headers $headers -ContentType "application/json" -Body (@{
  change_type = $ChangeType
  payload = @{ requested_from = "ops script" }
  requested_by = "ops-script"
} | ConvertTo-Json -Depth 5) | ConvertTo-Json -Depth 5
