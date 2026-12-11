description = [[
Discipline anti-faux-positif sur la gateway Talvi (port 8443, HTTPS) : la
version matche un avis de securite (soupcon LIKELY_VULN), mais une sonde
comportementale negative indique un backport -> on ne monte pas a VULN.
]]

author = "Ridgeline"
license = "Same as Nmap--See https://nmap.org/book/man-legal.html"
categories = {"vuln", "safe"}

local nmap = require "nmap"
local shortport = require "shortport"
local stdnse = require "stdnse"
local string = require "string"
local http = require "http"
local vulns = require "vulns"

ADVISORY_VERSION = "4.2.0"

portrule = shortport.port_or_service(8443, "https")

action = function(host, port)
  local vuln = {
    title = "Version matches published advisory",
    state = vulns.STATE.NOT_VULN,
    description = [[
La gateway annonce une version listee dans un avis de securite. Une
confirmation comportementale est requise avant toute affirmation de faille.]],
    risk_factor = "High",
  }
  local report = vulns.Report:new(SCRIPT_NAME, host, port)

  -- 1) lire la version
  local root = http.get(host, port, "/")
  if not root or not root.body then
    return report:make_output(vuln)
  end
  local server = (root.header and root.header["server"]) or ""
  local banner = server .. " " .. root.body
  if not string.find(banner, ADVISORY_VERSION, 1, true) then
    return report:make_output(vuln)
  end

  -- version matche l'avis -> SOUPCON (jamais VULN sur la version seule)
  vuln.state = vulns.STATE.LIKELY_VULN

  -- 2) sonde comportementale ACTIVE : on envoie (send) un probe avant tout VULN
  local confirmed = false
  local socket = nmap.new_socket()
  socket:set_timeout(5000)
  if socket:connect(host, port, "ssl") then
    socket:send("GET /vuln-check HTTP/1.0\r\n\r\n")
    local status, data = socket:receive_lines(10)
    socket:close()
    if status and string.find(data, "accepted%-without%-auth") then
      confirmed = true
    end
  end

  if confirmed then
    vuln.state = vulns.STATE.VULN
    vuln.check_results = {"Behavioral probe confirmed the flaw"}
  else
    vuln.check_results =
      {"Version matched but behavioral probe negative (backport suspected)"}
  end

  return report:make_output(vuln)
end
