description = [[
Detecte le build tag du service de management Talvi via l'en-tete
X-Talvi-Build, un detail que les scripts http standard ignorent.
]]

author = "Ridgeline"
license = "Same as Nmap--See https://nmap.org/book/man-legal.html"
categories = {"discovery", "safe"}

local shortport = require "shortport"
local http = require "http"

portrule = shortport.port_or_service(8080, "http")

action = function(host, port)
  local response = http.get(host, port, "/")
  if not response or not response.header then
    return nil
  end
  local build = response.header["x-talvi-build"]
  if not build then
    return nil
  end
  return "management console build tag: " .. build
end
