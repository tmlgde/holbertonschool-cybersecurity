description = [[
Discipline anti-faux-positif sur la gateway Talvi (port 8443, HTTPS) : la
version matche un avis de securite (soupcon LIKELY_VULN), mais une sonde
comportementale negative indique un backport -> on ne monte pas a VULN.
]]

author = "Ridgeline"
license = "Same as Nmap--See https://nmap.org/book/man-legal.html"
categories = {"vuln", "safe"}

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

  local root = http.get(host, port, "/")
  if not root or not root.body then
    return report:make_output(vuln)
  end
  local server = (root.header and root.header["server"]) or ""
  local banner = server .. " " .. root.body
  if not string.find(banner, ADVISORY_VERSION, 1, true) then
    return report:make_output(vuln)
  end

  vuln.state = vulns.STATE.LIKELY_VULN

  local probe = http.get(host, port, "/vuln-check")
  local confirmed = probe and probe.body
    and string.find(probe.body, "accepted%-without%-auth")

  if confirmed then
    vuln.state = vulns.STATE.VULN
    vuln.check_results = {"Behavioral probe confirmed the flaw"}
  else
    vuln.check_results =
      {"Version matched but behavioral probe negative (backport suspected)"}
  end

  return report:make_output(vuln)
end
