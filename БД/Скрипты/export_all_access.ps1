$ErrorActionPreference='Stop'
$base=Join-Path (Split-Path (Split-Path $PSScriptRoot -Parent) -Parent) 'БД/Исходные базы и выгрузки'
foreach($db in @('PhEfDB','sofi','DB_FE','indexFE')) {
 $con=New-Object System.Data.OleDb.OleDbConnection ('Provider=Microsoft.Jet.OLEDB.4.0;Data Source='+$base+'/'+$db+'.mdb;Mode=Read;');$con.Open()
 try {
$tables=@($con.GetSchema('Tables').Rows | Where-Object { $_.TABLE_TYPE -eq 'TABLE' -and $_.TABLE_NAME -notin @('Users','login_password','UserRole') } | ForEach-Object { [string]$_.TABLE_NAME })
 foreach($table in $tables) {
  $cmd=$con.CreateCommand();$cmd.CommandText='SELECT * FROM ['+$table+']';$r=$cmd.ExecuteReader()
  $schema=@(); for($i=0;$i -lt $r.FieldCount;$i++){$schema+=@{name=$r.GetName($i);type=$r.GetFieldType($i).FullName}}; [IO.File]::WriteAllText((Join-Path $base ($db+'_'+$table+'.schema.json')),(ConvertTo-Json -InputObject $schema),[Text.UTF8Encoding]::new($false)); $rows=New-Object System.Collections.Generic.List[object]
  while($r.Read()){$o=[ordered]@{};for($i=0;$i -lt $r.FieldCount;$i++){ $v=$r.GetValue($i);if($v -is [DBNull]){$v=$null};$o[$r.GetName($i)]=$v };$rows.Add([pscustomobject]$o)}
  $r.Close();$json=ConvertTo-Json -InputObject $rows.ToArray() -Depth 5
  [IO.File]::WriteAllText((Join-Path $base ($db+'_'+$table+'.json')),$json,[Text.UTF8Encoding]::new($false))
  Write-Output ($db+'/'+$table+': '+$rows.Count+' exported')
 }
 }finally{$con.Close()}
}