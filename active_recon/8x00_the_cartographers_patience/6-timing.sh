#!/bin/bash
nmap -Pn --top-ports 1000 --open --max-rate 2 -T1 10.10.10.20
