description = [[
Audit de credentials sur le service Talvi (port 9700) via le pattern Driver de
la lib brute : essaie les couples user/password (unpwdb) avec la commande AUTH
et enregistre les comptes valides (creds).
]]

author = "Ridgeline"
license = "Same as Nmap--See https://nmap.org/book/man-legal.html"
categories = {"auth", "intrusive"}

local nmap = require "nmap"
local shortport = require "shortport"
local stdnse = require "stdnse"
local string = require "string"
local brute = require "brute"
local creds = require "creds"

portrule = shortport.port_or_service(9700, "talvi")

local Driver = {}

function Driver:new(host, port)
  local o = {host = host, port = port}
  setmetatable(o, self)
  self.__index = self
  return o
end

function Driver:connect()
  self.socket = nmap.new_socket()
  self.socket:set_timeout(5000)
  return self.socket:connect(self.host, self.port)
end

function Driver:login(username, password)
  self.socket:send("AUTH " .. username .. " " .. password .. "\r\n")
  local status, data = self.socket:receive_lines(3)
  if status and string.find(data, "AUTH%-OK") then
	  nmap.registry.talvi = nmap.registry.talvi or {}
	  nmap.registry.talvi.cred = username .. ":" .. password
    return true, creds.Account:new(username, password, creds.State.VALID)
  end
  return false, brute.Error:new("Invalid credentials")
end

function Driver:disconnect()
  self.socket:close()
  return true
end

action = function(host, port)
  local engine = brute.Engine:new(Driver, host, port)
  engine.options.script_name = SCRIPT_NAME
  local status, result = engine:start()
  return result
end
