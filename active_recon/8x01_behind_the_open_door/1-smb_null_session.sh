#!/bin/bash

TARGET="files.carmichael.lab"

smbclient -L "//$TARGET" -N 2>/dev/null \
	| awk '$2 == "Disk" { print $1 } '\
	| grep -vE 'ADMIN\$|C\$|IPC\$|print\$|NETLOGON|SYSVOL' \
	| grep -w public

rpcclient -U "" -N "$TARGET" -c "lsaquery" 2>/dev/null \
	| awk -F': ' '/Domain Name:/ { print $2 }'

rpcclient -U "" -N "$TARGET" -c "enumdomusers" 1>&2
