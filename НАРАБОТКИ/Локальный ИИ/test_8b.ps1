$ErrorActionPreference='Stop'
$body=@{model='Bonsai-8B';messages=@(@{role='system';content='Отвечай кратко на русском языке.'},@{role='user';content='Из текста «Электрический ток проходит через проводник, и проводник нагревается» выдели входное воздействие, объект и результат. Верни только JSON с ключами input, object, output.'});max_tokens=160;temperature=0.2;seed=42;chat_template_kwargs=@{enable_thinking=$false}} | ConvertTo-Json -Depth 6
$watch=[Diagnostics.Stopwatch]::StartNew()
$result=Invoke-RestMethod 'http://127.0.0.1:8087/v1/chat/completions' -Method Post -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes($body)) -TimeoutSec 180
$watch.Stop()
@{request=($body|ConvertFrom-Json);response=$result;wall_seconds=$watch.Elapsed.TotalSeconds} | ConvertTo-Json -Depth 14 | Set-Content -Encoding utf8 (Join-Path $PSScriptRoot 'Результат теста 8B.json')
$result.choices[0].message | ConvertTo-Json
$result.timings | ConvertTo-Json
Write-Output ('Wall seconds: '+$watch.Elapsed.TotalSeconds)