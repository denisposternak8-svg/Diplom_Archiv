$ErrorActionPreference = 'Stop'
foreach ($file in Get-ChildItem -LiteralPath 'C:/Users/rpden/OneDrive/Desktop/Диплом/БД/Исходные базы и выгрузки' -Filter *.mdb) {
 Write-Output ('DATABASE: ' + $file.Name)
 $con = New-Object System.Data.OleDb.OleDbConnection
 $con.ConnectionString = 'Provider=Microsoft.Jet.OLEDB.4.0;Data Source=' + $file.FullName + ';Mode=Read;'
 try {
  $con.Open()
  $schema = $con.GetSchema('Tables')
  foreach ($row in $schema.Rows) {
   if ($row.TABLE_TYPE -eq 'TABLE') {
    $name = [string]$row.TABLE_NAME
    $cmd = $con.CreateCommand(); $cmd.CommandText = 'SELECT COUNT(*) FROM [' + $name.Replace(']',']]') + ']'
    Write-Output ($name + ' | rows=' + $cmd.ExecuteScalar())
    $cmd.CommandText = 'SELECT TOP 1 * FROM [' + $name + ']'; $reader = $cmd.ExecuteReader(); $cols = $reader.GetSchemaTable()
    Write-Output (($cols.Rows | ForEach-Object { $_.ColumnName }) -join ', '); $reader.Close()
   }
  }
 } catch {Write-Output $_.Exception.Message} finally {$con.Close()}
}

