description = [[
Detecte le build tag du service de management Talvi via l'en-tete
X-Talvi-Build, un detail que les scripts http standard ignorent.
]]

author = "Ridgeline"
license = "Same as Nmap--See https://nmap.org/book/man-legal.html"
categories = {"discovery", "safe"}

local shortport = require "shortport"
local http = require "http"
local string = require "string"
local stdnse = require "stdnse"

portrule = shortport.port_or_service(8080, "http")

action = function(host, port)
  local response = http.get(host, port, "/")
  if not response or not response.header then
    return nil
  end
  local header = response.header["x-talvi-build"] or ""
  -- extraction active du detail ignore : on repere (find) puis on isole (match)
  if not string.find(header, "TALVI") then
    return nil
  end
  local build = string.match(header, "TALVI%-MGMT%-[%d.]+")
  if not build then
    return nil
  end
  -- sortie structuree NSE : stdnse.output_table (ou stdnse.format_output)
  local output = stdnse.output_table()
  output["management console build tag"] = build
  return output
end
