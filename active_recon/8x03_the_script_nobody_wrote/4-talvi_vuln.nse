description = [[
Confirme par comportement une interface de commande non authentifiee sur le
service de management Talvi (port 9700) : envoie VULN-CHECK et verifie que le
probe privilegie est accepte sans authentification. Rapporte via la lib vulns.
]]

author = "Ridgeline"
license = "Same as Nmap--See https://nmap.org/book/man-legal.html"
categories = {"vuln", "safe"}

local nmap = require "nmap"
local shortport = require "shortport"
local stdnse = require "stdnse"
local string = require "string"
local vulns = require "vulns"

portrule = shortport.port_or_service(9700, "talvi")

action = function(host, port)
  local vuln = {
    title = "Talvi Management Service unauthenticated command interface",
    state = vulns.STATE.NOT_VULN,
    description = [[
Le service de management expose une interface de commande privilegiee qui
repond a un probe privilegie sans exiger d'authentification.]],
    risk_factor = "High",
  }
  local report = vulns.Report:new(SCRIPT_NAME, host, port)

  local socket = nmap.new_socket()
  socket:set_timeout(5000)
  if not socket:connect(host, port) then
    return report:make_output(vuln)
  end
  socket:send("VULN-CHECK\r\n")
  local status, data = socket:receive_lines(3)
  socket:close()

  if status and string.find(data, "accepted%-without%-auth") then
    vuln.state = vulns.STATE.VULN
    vuln.check_results = {"Behavioral probe returned the privileged response"}
    -- on depose le finding confirme dans le registry (consolidation Task 8)
    nmap.registry.talvi = nmap.registry.talvi or {}
    nmap.registry.talvi.vuln = vuln.title
  end

  return report:make_output(vuln)
end
