description = [[
Script post-scan de consolidation : relit les trouvailles deposees dans le
registry Nmap par les scripts Talvi (version, vulnerabilite, identifiant) et
les combine en un seul constat que seule la suite, executee ensemble, revele.
]]
author = "Ridgeline"
license = "Same as Nmap--See https://nmap.org/book/man-legal.html"
categories = {"safe"}

local nmap = require "nmap"
local stdnse = require "stdnse"
local string = require "string"

-- postrule : s'execute APRES tous les scans, sans hote ni port.
-- on ne tourne que si la suite a bien depose des trouvailles dans le registry.
postrule = function()
  return nmap.registry.talvi ~= nil
end

-- action d'un postrule : aucune arg (ni host ni port), on lit juste la boite
action = function()
  local t = nmap.registry.talvi

  -- on relit les trois miettes laissees par les scripts 3, 4 et 6
  local version = t.version and string.match(t.version, "%d+%.%d+%.%d+")
  local vuln = t.vuln
  local cred = t.cred and string.match(t.cred, "([^:]+):")

  -- il faut les trois reunies pour que le constat emerge
  if not (version and vuln and cred) then
    return nil
  end

  -- la trouvaille que seule la suite integree revele
  local line = "Talvi-MGMT " .. version .. " on 9700: confirmed command interface + valid " .. cred .. " creds = full management access path"

  -- format_output(true, {...}) => nom du script sur une ligne, constat indente
  return stdnse.format_output(true, {line})
end
