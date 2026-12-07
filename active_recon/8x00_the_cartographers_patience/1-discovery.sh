#!/bin/bash
nmap -sn -n -T2 --reason -PS22,80,443 -PA80,443 -PU53,123,161 10.10.10.0/24
