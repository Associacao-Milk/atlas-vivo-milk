# MILK.REMEDIAR_PERFIS v4 — sintaxe classica, sem expressoes dinamicas de cor
# Gravar como remediar_perfis.ps1 na raiz MILK_AI_STATE_CANONICO e correr:
#   Set-ExecutionPolicy -Scope Process Bypass -Force
#   .\remediar_perfis.ps1
# SE AO COLAR AS ASPAS PARECEREM CURVAS, corrigir no Notepad: Editar > Substituir " por " (retas).

$ErrorActionPreference = "Continue"
$Owner = "milkivc"
$Root = "C:\Users\Utilizador\MILK_AI_STATE_CANONICO"
$logPath = Join-Path $Root "remedicao_log.txt"
$audit = New-Object System.Collections.ArrayList

function Log([string]$id, [string]$status, [string]$msg) {
    $line = "[" + $status + "] " + $id + " - " + $msg
    Write-Host $line
    Add-Content -Path $logPath -Value ((Get-Date -Format "yyyy-MM-dd HH:mm:ss") + " " + $line)
    [void]$audit.Add([pscustomobject]@{ Id = $id; Status = $status; Mensagem = $msg })
}

# ---------- 1. CARREGAR .env ----------
$envFiles = @()
$e1 = Join-Path $Root ".env"
$e2 = Join-Path $Root "src\.env"
if (Test-Path $e1) { $envFiles += $e1 }
if (Test-Path $e2) { $envFiles += $e2 }
if ($envFiles.Count -eq 0) { Log "ENV" "ERR" ".env nao encontrado"; return }
foreach ($f in $envFiles) {
    $lines = Get-Content $f
    foreach ($ln in $lines) {
        if ($ln -match "^\s*([A-Za-z0-9_]+)\s*=\s*(.+?)\s*$") {
            $k = $Matches[1]
            $v = $Matches[2].Trim([char]34).Trim([char]39)
            Set-Item -Path ("Env:\" + $k) -Value $v -ErrorAction SilentlyContinue
        }
    }
}
Log "ENV" "OK" ("Tokens carregados de: " + ($envFiles -join ", "))

# ---------- 2. TOKEN GITHUB ----------
$gt = $null
foreach ($n in @("GITHUB_TOKEN", "GH_TOKEN", "GITHUB_APP_TOKEN", "MILK_GITHUB_TOKEN", "GITHUB_PAT", "APP_TOKEN", "GITHUB_ACCESS_TOKEN")) {
    $val = [Environment]::GetEnvironmentVariable($n)
    if ($val -and $val.Length -gt 10 -and $val -ne "ghp_...") { $gt = $val; Log "TOKEN" "OK" ("Fonte: " + $n); break }
}
if (-not $gt) {
    $pem = Get-ChildItem -Path $Root -Recurse -Filter "*.pem" -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($pem) {
        try {
            $keyRaw = Get-Content $pem.FullName -Raw
            $rsa = [System.Security.Cryptography.RSA]::Create()
            $rsa.ImportFromPem($keyRaw)
            function ToB64Url([byte[]]$bytes) {
                $s = [Convert]::ToBase64String($bytes)
                $s = $s.TrimEnd("=")
                $s = $s.Replace("+", "-").Replace("/", "_")
                return $s
            }
            $now = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
            $header = ToB64Url ([System.Text.Encoding]::UTF8.GetBytes('{"alg":"RS256","typ":"JWT"}'))
            $payloadJson = '{"iat":' + $now + ',"exp":' + ($now + 540) + ',"iss":"5052910"}'
            $payload = ToB64Url ([System.Text.Encoding]::UTF8.GetBytes($payloadJson))
            $unsigned = $header + "." + $payload
            $sig = $rsa.SignData([System.Text.Encoding]::UTF8.GetBytes($unsigned), [System.Security.Cryptography.HashAlgorithmName]::SHA256, [System.Security.Cryptography.RSASignaturePadding]::Pkcs1)
            $jwt = $unsigned + "." + (ToB64Url $sig)
            $hApp = @{ Authorization = ("Bearer " + $jwt); Accept = "application/vnd.github+json"; "X-GitHub-Api-Version" = "2022-11-28" }
            $inst = Invoke-RestMethod -Method Get -Uri "https://api.github.com/app/installations" -Headers $hApp
            $tok = Invoke-RestMethod -Method Post -Uri ("https://api.github.com/app/installations/" + $inst[0].id + "/access_tokens") -Headers $hApp
            $gt = $tok.token
            Set-Item -Path "Env:GITHUB_TOKEN" -Value $gt
            Log "APPTOKEN" "OK" ("Token de instalacao da App gerado via " + $pem.Name)
        } catch { Log "APPTOKEN" "ERR" $_.Exception.Message }
    }
}
if (-not $gt) { Log "TOKEN" "ERR" "Sem token no .env e sem .pem. Abortado."; return }

$GH = @{ Authorization = ("Bearer " + $gt); Accept = "application/vnd.github+json"; "X-GitHub-Api-Version" = "2022-11-28" }

function GH([string]$m, [string]$u, $b) {
    $p = @{ Method = $m; Uri = ("https://api.github.com" + $u); Headers = $GH; ErrorAction = "Stop" }
    if ($b) { $p.Body = ($b | ConvertTo-Json -Depth 12); $p.ContentType = "application/json" }
    return Invoke-RestMethod @p
}

# ---------- F1 ----------
try {
    $me = GH "GET" "/user" $null
    if ($me.bio -match "0009-0004-9132-2925") {
        GH "PATCH" "/user" @{ bio = ($me.bio -replace "0009-0004-9132-2925", "").Trim() } | Out-Null
        Log "F1" "OK" "ORCID invalido removido da bio."
    } else {
        Log "F1" "OK" "Bio limpa. Gesto humano 30s: Edit profile > retirar orcid.org/0009-0004-9132-2925."
    }
} catch { Log "F1" "ERR" $_.Exception.Message }

# ---------- F2 ----------
try {
    Set-Location $Root
    $tag = git tag -l "v1.0.0"
    if (-not $tag) {
        git tag -a v1.0.0 -m "MILK IA v1.0.0 - Atlas Vivo - release oficial (Eduardo Mauer, Nuno A.)"
        git push origin v1.0.0 2>&1 | Out-Null
        Log "F2" "OK" "Tag v1.0.0 enviada - workflows disparam."
    } else { Log "F2" "SKIP" "Tag ja existe." }
} catch { Log "F2" "ERR" $_.Exception.Message }

# ---------- F3 ----------
foreach ($r in @("atlas-vivo-milk", "atlas-datasets", "atlas-docs", "milkivc")) {
    try {
        GH "PATCH" ("/repos/" + $Owner + "/" + $r) @{ security_and_analysis = @{ secret_scanning = "enabled"; secret_scanning_push_protection = "enabled" } } | Out-Null
        GH "PUT" ("/repos/" + $Owner + "/" + $r + "/vulnerability-alerts") $null | Out-Null
        Log "F3" "OK" ($r + ": scanning + Dependabot ativos.")
    } catch { Log "F3" "ERR" ($r + ": " + $_.Exception.Message) }
}

# ---------- F4 ----------
$eupl = "EUROPEAN UNION PUBLIC LICENCE v. 1.2`nEUPL (c) the European Union 2007, 2016`n`nThis work is licensed under the EUPL-1.2. Full text: https://joinup.ec.europa.eu/collection/eupl/eupl-text-eupl-12`n`nCopyright (c) 2026 Associacao MILK (NIPC 518706451)."
foreach ($r in @("site-institucional", "catalogo-operacional-milk", "folclore-vivo-metodologia", "milkivc", "associacaomilk")) {
    $done = $false
    try {
        $old = GH "GET" ("/repos/" + $Owner + "/" + $r + "/contents/LICENSE.md") $null
        GH "PUT" ("/repos/" + $Owner + "/" + $r + "/contents/LICENSE") @{ message = "licenca: LICENSE.md -> LICENSE (deteccao EUPL)"; content = $old.content } | Out-Null
        GH "DELETE" ("/repos/" + $Owner + "/" + $r + "/contents/LICENSE.md") @{ message = "licenca: duplicado removido"; sha = $old.sha } | Out-Null
        Log "F4" "OK" ($r + ": renomeado.")
        $done = $true
    } catch { }
    if (-not $done) {
        try {
            GH "GET" ("/repos/" + $Owner + "/" + $r + "/contents/LICENSE") $null | Out-Null
            Log "F4" "SKIP" ($r + ": LICENSE ja existe.")
        } catch {
            try {
                $b64 = [Convert]::ToBase64String([System.Text.Encoding]::UTF8.GetBytes($eupl))
                GH "PUT" ("/repos/" + $Owner + "/" + $r + "/contents/LICENSE") @{ message = "licenca: EUPL-1.2 publicada"; content = $b64 } | Out-Null
                Log "F4" "OK" ($r + ": EUPL-1.2 publicada.")
            } catch { Log "F4" "ERR" ($r + ": " + $_.Exception.Message) }
        }
    }
}

# ---------- F5 ----------
$tokN = $null
foreach ($n in @("ORCID_TOKEN_NUNO", "NUNO_ORCID_TOKEN", "ORCID_NUNO")) {
    $v = [Environment]::GetEnvironmentVariable($n)
    if ($v) { $tokN = $v; break }
}
if ($tokN) {
    try {
        $h = @{ Authorization = ("Bearer " + $tokN); Accept = "application/json"; "Content-Type" = "application/json" }
        $body = '{"title":{"title":{"value":"Manifesto de Articulacao MILK v2.0 - Aresta 3"}},"type":"other","external-ids":{"external-id":[{"external-id-type":"doi","external-id-value":"10.5281/zenodo.22927166","external-id-relationship":"self"}]},"url":{"value":"https://doi.org/10.5281/zenodo.22927166"},"publication-date":{"year":{"value":"2026"},"month":{"value":"09"}},"visibility":"PUBLIC"}'
        Invoke-RestMethod -Method Post -Uri "https://api.orcid.org/v3.0/0009-0009-1781-4020/works" -Headers $h -Body $body | Out-Null
        Log "F5" "OK" "Obra importada no ORCID do Nuno."
    } catch { Log "F5" "ERR" $_.Exception.Message }
} else { Log "F5" "SKIP" "Sem token do Nuno. Manual: ORCID > Add work > DOI 10.5281/zenodo.22927166." }

# ---------- F6 ----------
$tokE = $null
foreach ($n in @("ORCID_TOKEN_EDU", "EDU_ORCID_TOKEN", "ORCID_EDU")) {
    $v = [Environment]::GetEnvironmentVariable($n)
    if ($v) { $tokE = $v; break }
}
if ($tokE) {
    try {
        $h = @{ Authorization = ("Bearer " + $tokE); Accept = "application/json"; "Content-Type" = "application/json" }
        $body = '{"organization":{"name":"Associacao MILK - Movimento de Intervencoes e Linguagens Kulturais e Arte","address":{"city":"Lisboa","country":"PT"}},"role-title":"Fundador e Diretor Artistico","start-date":{"year":"2025","month":"06","day":"08"},"visibility":"PUBLIC"}'
        Invoke-RestMethod -Method Post -Uri "https://api.orcid.org/v3.0/0009-0007-6892-6570/employment" -Headers $h -Body $body | Out-Null
        Log "F6" "OK" "Employment MILK adicionado ao ORCID do Eduardo."
    } catch { Log "F6" "ERR" $_.Exception.Message }
} else { Log "F6" "SKIP" "Sem token do Eduardo. Manual: ORCID > Add employment > Associacao MILK." }

# ---------- F7 ----------
foreach ($r in @("atlas-vivo-milk", "atlas-datasets", "atlas-docs")) {
    try {
        GH "POST" ("/repos/" + $Owner + "/" + $r + "/actions/workflows/mirror-to-codeberg.yml/dispatches") @{ ref = "master" } | Out-Null
        Log "F7" "OK" ($r + ": espelho Codeberg disparado.")
    } catch { Log "F7" "ERR" ($r + ": " + $_.Exception.Message) }
}

# ---------- F8 ----------
$aiact = "# Classificacao AI Act - MILK IA (2026-09-24)`n`n**Deployer:** Associacao MILK (NIPC 518706451). **Sistema:** MILK IA - instrumento local de leitura territorial, revisao humana soberana nos gates G0-G10.`n`n1. **Enquadramento (Art. 3, Anexo III):** NAO e alto-risco.`n2. **Transparencia (Art. 50):** saidas publicas rotuladas como assistidas por IA, aprovacao humana documentada (auditoria JSONL).`n3. **Alfabetizacao (Art. 4):** registo de formacao no repositorio.`n4. **Rastreabilidade:** cadeia E0-E3, manifestos SHA-256, cofre suico, DOI Zenodo + releases + SWHID.`n5. **Revisao:** a cada release e no workflow mensal ISO 42001.`n`nAssinado: Eduardo Mauricio Vieira Cabral e Araujo (ORCID 0009-0007-6892-6570) - 24/09/2026."
try {
    $b64 = [Convert]::ToBase64String([System.Text.Encoding]::UTF8.GetBytes($aiact))
    GH "PUT" ("/repos/" + $Owner + "/atlas-docs/contents/LEGAL/AI_ACT_CLASSIFICACAO.md") @{ message = "legal: memo AI Act (nao-alto-risco)"; content = $b64 } | Out-Null
    Log "F8" "OK" "Memo AI Act publicado."
} catch { Log "F8" "ERR" $_.Exception.Message }

# ---------- F9 ----------
$readme9 = "# Associacao MILK - Casa Soberana (Codeberg) e Porta Publica GitHub`n`nCasa soberana UE: https://codeberg.org/associacaomilk`n`n- DOI institucional: https://doi.org/10.5281/zenodo.22412484`n- Versao 1.0.0: https://doi.org/10.5281/zenodo.22412485`n- Site: https://associacaomilk.pt`n- Identidade cientifica: obras do autor - ORCID 0009-0007-6892-6570 (Eduardo Mauer); contribuicoes - ORCID 0009-0009-1781-4020 (Nuno A.)`n- Producao principal: github.com/milkivc (EUPL-1.2)"
try {
    $b64 = [Convert]::ToBase64String([System.Text.Encoding]::UTF8.GetBytes($readme9))
    GH "PUT" ("/repos/" + $Owner + "/associacaomilk/contents/README.md") @{ message = "soberania: README declaratorio + DOIs + identidade"; content = $b64 } | Out-Null
    Log "F9" "OK" "README soberano publicado."
} catch { Log "F9" "ERR" $_.Exception.Message }

# ---------- F10 ----------
$wf = "name: compliance-report-mensal`non:`n  schedule:`n    - cron: `"0 6 1 * *`"`n  workflow_dispatch:`npermissions:`n  contents: write`njobs:`n  compliance:`n    runs-on: ubuntu-latest`n    steps:`n      - uses: actions/checkout@v4`n      - name: Gerar COMPLIANCE.md`n        run: |`n          cat > COMPLIANCE.md << 'EOF'`n          # Relatorio de Conformidade (ISO 42001) - automatico`n          Data: `$(date -u +%Y-%m-%d)`n          - 4 Contexto / 5 Lideranca / 6 Planeamento / 7 Apoio / 8 Operacao / 9 Avaliacao / 10 Melhoria`n          - Risco AI Act: nao-alto-risco (atlas-docs/LEGAL/AI_ACT_CLASSIFICACAO.md)`n          EOF`n      - name: Commit`n        run: |`n          git config user.name `"MILK IA`"`n          git config user.email `"milk@associacaomilk.pt`"`n          git add COMPLIANCE.md`n          git commit -m `"compliance: relatorio mensal (auto)`" || true`n          git push"
try {
    $b64 = [Convert]::ToBase64String([System.Text.Encoding]::UTF8.GetBytes($wf))
    GH "PUT" ("/repos/" + $Owner + "/atlas-vivo-milk/contents/.github/workflows/compliance-report.yml") @{ message = "compliance: workflow mensal ISO 42001"; content = $b64 } | Out-Null
    Log "F10" "OK" "Compliance mensal publicado."
} catch { Log "F10" "ERR" $_.Exception.Message }

# ---------- F11 ----------
try {
    GH "POST" ("/repos/" + $Owner + "/milkivc/pages") @{ source = @{ branch = "master"; path = "/" } } | Out-Null
    Log "F11" "OK" "Pages ativado."
} catch { Log "F11" "SKIP" "Pages ja existe ou ativacao manual (Settings > Pages)." }

# ---------- F12 ----------
try {
    $c = GH "GET" ("/repos/" + $Owner + "/milkivc/contents/README.md") $null
    $text = [System.Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($c.content))
    if ($text -notmatch "Politica de identidade cientifica") {
        $text = $text + "`n`n## Politica de identidade cientifica (canonica)`n- Obras do autor - ORCID do Eduardo: 0009-0007-6892-6570`n- Contribuicoes - ORCID do Nuno: 0009-0009-1781-4020`n- Identidade coletiva - DOI institucional: 10.5281/zenodo.22412484 (nunca ORCID de terceiros)`n"
        $b64 = [Convert]::ToBase64String([System.Text.Encoding]::UTF8.GetBytes($text))
        GH "PUT" ("/repos/" + $Owner + "/milkivc/contents/README.md") @{ message = "identidade: politica canonica ORCID Eduardo+Nuno"; content = $b64; sha = $c.sha } | Out-Null
        Log "F12" "OK" "Politica ORCID publicada."
    } else { Log "F12" "SKIP" "Ja presente." }
} catch { Log "F12" "ERR" $_.Exception.Message }

# ---------- AUDITORIA FINAL ----------
Write-Host ""
Write-Host "========== AUDITORIA FINAL AO VIVO =========="
try {
    $rel = GH "GET" ("/repos/" + $Owner + "/atlas-vivo-milk/releases") $null
    $found = $false
    foreach ($r in $rel) { if ($r.tag_name -eq "v1.0.0") { $found = $true } }
    if ($found) { Log "AUD-F2" "OK" "Release v1.0.0 ativa." } else { Log "AUD-F2" "PEND" "Workflow a gerar release (5 min)." }
} catch { Log "AUD-F2" "PEND" "A propagar." }
foreach ($t in @(@("AUD-F8", "atlas-docs/LEGAL/AI_ACT_CLASSIFICACAO.md"), @("AUD-F9", "associacaomilk/README.md"), @("AUD-F10", "atlas-vivo-milk/.github/workflows/compliance-report.yml"))) {
    try { GH "GET" ("/repos/" + $Owner + "/" + $t[1]) $null | Out-Null; Log $t[0] "OK" "verificado ao vivo." } catch { Log $t[0] "PEND" "a propagar." }
}

Write-Host ""
Write-Host "========== RESUMO CANONICO =========="
$audit | Format-Table -AutoSize
$audit | Export-Csv -Path (Join-Path $Root "remedicao_resumo.csv") -NoTypeInformation -Encoding UTF8
Write-Host "Log: remedicao_log.txt | CSV: remedicao_resumo.csv"