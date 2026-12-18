-- Verbatim XML conversion functions from BeardLib 5.2.0 Classes/Utils/FileIO.lua,
-- commit 95eb1c0c84e3f07d36f28a5e69197ec3b5c59046. The final return exports the
-- local converter to its test; no conversion statement below is modified.
local function BLTXMLParseData(input)
	if input == "true" then
		return true
	elseif input == "false" then
		return false
	elseif tonumber(input) then
		return tonumber(input)
	end

	return input
end

local function BLTXMLToScriptSerializerOutput(input)
	if input.name == "value_node" then
		return input.params and BLTXMLParseData(input.params.value)
	end

	local output = {}
	output._meta = input.name

	for index, data in ipairs(input) do
		local converted = BLTXMLToScriptSerializerOutput(data)
		output[index] = converted
		output[data.name] = converted
	end

	for parameter, value in pairs(input.params) do
		output[parameter] = BLTXMLParseData(value)
	end

	return output
end

return BLTXMLToScriptSerializerOutput
