description = [[
Detection de version du service de management Talvi (port 9700) : envoie la
commande VERSION du protocole custom et parse le produit + la version, la ou
le -sV integre reste muet.
]]

author = "Ridgeline"
license = "Same as Nmap--See https://nmap.org/book/man-legal.html"
categories = {"version"}

local nmap = require "nmap"
local shortport = require "shortport"
local stdnse = require "stdnse"
local string = require "string"

portrule = shortport.port_or_service(9700, "talvi")

action = function(host, port)
  local socket = nmap.new_socket()
  socket:set_timeout(5000)
  if not socket:connect(host, port) then
    return nil
  end
  socket:send("VERSION\r\n")
  local status, data = socket:receive_lines(3)
  socket:close()
  if not status then
    return nil
  end
  local product = string.match(data, "PRODUCT ([^\r\n]+)")
  local version = string.match(data, "VERSION ([^\r\n]+)")
  if not product or not version then
    return nil
  end
  port.version = port.version or {}
  port.version.name = "talvi-mgmt"
  port.version.product = product
  port.version.version = version
  nmap.set_port_version(host, port, "hardmatched")

  -- on depose le finding dans le registry pour la consolidation (Task 8)
  nmap.registry.talvi = nmap.registry.talvi or {}
  nmap.registry.talvi.version = product .. " " .. version

  local output = stdnse.output_table()
  output["version"] = product .. " " .. version
  return output
end
