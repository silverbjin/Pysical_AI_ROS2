$ErrorActionPreference='Stop'
$p=Join-Path $PSScriptRoot '../scripts/audit_ch15_owner_p2_r01.ps1'
$t=$null;$e=$null
$ast=[System.Management.Automation.Language.Parser]::ParseFile($p,[ref]$t,[ref]$e)
if($e.Count){$e|Format-List;throw 'AUDIT_PARSE_FAIL'}
$plan=@(& $p)
if($plan.Count -ne 1 -or $plan[0] -notmatch '^CH15_P2_R01_PLAN_ONLY'){throw 'PLAN_CONTRACT_FAIL'}
$f=$ast.Find({param($n) $n -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -ceq 'Get-ConfigAuditDecision'},$true)
if(-not $f){throw 'MISSING_DECISION'}
. ([scriptblock]::Create($f.Extent.Text))
if((Get-ConfigAuditDecision $true $true $true $true 'time.windows.com,0x8') -ne 'ADAPTIVE_STATIC_MATCH_REVIEW_REQUIRED'){throw 'ADAPTIVE_FAIL'}
if((Get-ConfigAuditDecision $true $true $true $true 'time.windows.com,0x9') -ne 'ORIGINAL_STATIC_MATCH_REVIEW_REQUIRED'){throw 'ORIGINAL_FAIL'}
foreach($i in 0..3){
    $b=@($true,$true,$true,$true);$b[$i]=$false
    if((Get-ConfigAuditDecision $b[0] $b[1] $b[2] $b[3] 'time.windows.com,0x8') -ne 'P2_CONFIGURATION_CONFLICT_HOLD'){throw 'FAIL_CLOSED'}
}
if((Get-ConfigAuditDecision $true $true $true $true 'foreign,0x8') -ne 'P2_CONFIGURATION_CONFLICT_HOLD'){throw 'FOREIGN_FAIL'}
Write-Output 'P2_R01_PARSER_PLAN_DECISION_FIXTURE_PASS; owner=false; clock_mutation=false'
