action = function(host, port)
  local socket = nmap.new_socket()
  socket:set_timeout(5000)
  local ok = socket:connect(host, port)
  if not ok then
    return nil
  end
  socket:send("HELLO\r\n")
  local status, banner = socket:receive_lines(1)
  socket:close()
  if not status then
    return nil
  end
  banner = string.gsub(banner, "[\r\n]", "")
  -- parsing du detail identifiant : on repere (find) puis on isole (match)
  if not string.find(banner, "TALVI") then
    return nil
  end
  local detail = string.match(banner, "TALVI%-MGMT.*")
  if not detail then
    return nil
  end
  local output = stdnse.output_table()
  output["service banner"] = detail
  return output
end
