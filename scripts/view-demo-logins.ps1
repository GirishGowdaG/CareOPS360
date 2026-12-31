# Run interactively as the Windows user who provisioned the demo.
param([switch]$Check)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Security
Add-Type -AssemblyName System.Windows.Forms
$file=Join-Path $env:LOCALAPPDATA 'CareOps360\demo-logins.bin'
$bytes=[System.Security.Cryptography.ProtectedData]::Unprotect([IO.File]::ReadAllBytes($file),$null,[System.Security.Cryptography.DataProtectionScope]::CurrentUser)
$vault=([Text.Encoding]::UTF8.GetString($bytes) | ConvertFrom-Json).passwords
[Array]::Clear($bytes,0,$bytes.Length)
$form=New-Object Windows.Forms.Form
$form.Text='CareOps 360 | Private demo logins'
$form.ClientSize=New-Object Drawing.Size(420,158)
$form.StartPosition='CenterScreen'
$roles=New-Object Windows.Forms.ComboBox
$roles.DropDownStyle='DropDownList'
$roles.SetBounds(20,18,380,28)
$roles.Items.AddRange(@('admin','staff','patient'))
$box=New-Object Windows.Forms.TextBox
$box.SetBounds(20,59,380,28)
$box.ReadOnly=$true
$box.UseSystemPasswordChar=$true
$toggle=New-Object Windows.Forms.CheckBox
$toggle.Text='Show password for selected demo account'
$toggle.SetBounds(20,98,380,30)
$toggle.Add_CheckedChanged({$box.UseSystemPasswordChar=(-not $toggle.Checked)})
$roles.Add_SelectedIndexChanged({$toggle.Checked=$false; $box.Text=$vault.($roles.SelectedItem)})
$form.Controls.AddRange(@($roles,$box,$toggle))
$roles.SelectedIndex=0
try {
    if ($Check) {
        foreach ($role in 'admin','staff','patient') {
            $roles.SelectedItem=$role
            if ($box.Text.Length -lt 20 -or -not $box.UseSystemPasswordChar) { throw 'Viewer check failed' }
        }
        Write-Output 'Three masked entries verified'
    } else { [void]$form.ShowDialog() }
} finally {$box.Clear();$form.Dispose();$vault=$null}
