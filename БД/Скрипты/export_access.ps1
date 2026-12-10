$ErrorActionPreference='Stop'
$base=Join-Path (Split-Path (Split-Path $PSScriptRoot -Parent) -Parent) 'БД/Исходные базы и выгрузки'
foreach($db in @('PhEfDB','sofi','DB_FE','indexFE')) {
 $con=New-Object System.Data.OleDb.OleDbConnection ('Provider=Microsoft.Jet.OLEDB.4.0;Data Source='+$base+'/'+$db+'.mdb;Mode=Read;');$con.Open()
 try {
 $tables=switch($db){'PhEfDB'{@('FEText','Thes','Param','ThesChild')};'sofi'{@('FEText','Thes','Param','ThesChild')};'DB_FE'{@('db_fe','new_FE','VOZ11')};'indexFE'{@('NameEffect','Voc')}}
 foreach($table in $tables) {
  $cmd=$con.CreateCommand();$cmd.CommandText='SELECT * FROM ['+$table+']';$r=$cmd.ExecuteReader()
  $rows=New-Object System.Collections.Generic.List[object]
  while($r.Read()){$o=[ordered]@{};for($i=0;$i -lt $r.FieldCount;$i++){ $v=$r.GetValue($i);if($v -is [DBNull]){$v=$null};$o[$r.GetName($i)]=$v };$rows.Add([pscustomobject]$o)}
  $r.Close();$json=ConvertTo-Json -InputObject $rows.ToArray() -Depth 5
  [IO.File]::WriteAllText((Join-Path $base ($db+'_'+$table+'.json')),$json,[Text.UTF8Encoding]::new($false))
  Write-Output ($db+'/'+$table+': '+$rows.Count+' exported')
 }
 }finally{$con.Close()}
}