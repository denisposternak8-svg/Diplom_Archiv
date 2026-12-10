$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$items=@(
 @{url='https://github.com/PrismML-Eng/llama.cpp/releases/download/prism-b10787-73bfe6c/llama-prism-b10787-73bfe6c-bin-win-cpu-x64.zip';path='НАРАБОТКИ/Локальный ИИ/Загрузки/llama-prism-cpu-x64.zip';hash='ab1ea7cfc23fdac244088fd6f1762d0efa24d3d79fe18d4f16c496cc00775728'},
 @{url='https://github.com/protegeproject/protege-distribution/releases/download/protege-5.6.9/Protege-5.6.9-win.zip';path='БД/Программы/Загрузки/Protege-5.6.9-win.zip';hash='656db16bbaa93ea8ac25f553e86c4ab0f2e58edd3470301d9c79452facc7a01c'},
 @{url='https://huggingface.co/prism-ml/Bonsai-1.7B-gguf/resolve/main/Bonsai-1.7B-Q1_0.gguf';path='НАРАБОТКИ/Локальный ИИ/Модели/Bonsai-1.7B-Q1_0.gguf';hash='3d7c6c90dd98717a203adb22d5eacd2581850e40aa5327e144b97766cae5f7e3'}
)
foreach($item in $items){
 Invoke-WebRequest -Uri $item.url -OutFile $item.path
 $actual=(Get-FileHash -LiteralPath $item.path -Algorithm SHA256).Hash.ToLower()
 if($actual -ne $item.hash){throw ('Checksum mismatch: '+$item.path)}
 Write-Output ('Downloaded and verified: '+$item.path)
}
$items | ConvertTo-Json | Set-Content -Encoding utf8 'НАРАБОТКИ/Локальный ИИ/Загрузки/источники.json'
