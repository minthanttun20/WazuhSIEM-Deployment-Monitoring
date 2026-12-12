# Run ONLY on the isolated Win10 test VM, in an elevated PowerShell.
#
# BEFORE running: Windows Security > Virus & threat protection > Manage settings
#   -> turn Tamper Protection OFF (otherwise the Set-MpPreference line below is ignored).
# Defender's AMSI scanner blocks the installer script ("This script contains malicious content")
# unless real-time protection is off. Lab VM only, never your host PC.
# The VM needs internet for this step: apply the firewall block afterwards.

$ErrorActionPreference = 'Stop'

Add-MpPreference -ExclusionPath 'C:\AtomicRedTeam'
Set-MpPreference -DisableRealtimeMonitoring $true

Set-ExecutionPolicy Bypass -Scope Process -Force
IEX (IWR 'https://raw.githubusercontent.com/redcanaryco/invoke-atomicredteam/master/install-atomicredteam.ps1' -UseBasicParsing)
Install-AtomicRedTeam -getAtomics -Force

Import-Module 'C:\AtomicRedTeam\invoke-atomicredteam\Invoke-AtomicRedTeam.psd1' -Force
Invoke-AtomicTest T1053.005 -ShowDetailsBrief   # lists tests only, runs nothing
