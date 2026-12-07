#!/bin/bash
nmap -Pn -sS -sV -g 53 -f -p 3306 -T2 10.10.10.10
