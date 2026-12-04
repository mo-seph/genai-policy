--[[
Pandoc Lua filter for policy sets.

Checks the heading structure of a policy.md file and adds a reference list
placeholder at the end so that citeproc has somewhere to put the bibliography.

  ##     area                 (no id needed)
  ###    concern   {#id}      (id required)
  ####   response  {#id}      (id required; first block must be a paragraph)
  #####  Supporting | Dissenting | Implementation

Errors make tools/build.py fail the set; warnings are printed only.
Messages go to stderr prefixed "policy: error:" / "policy: warning:", which
tools/build.py picks up.
]]

local PARTS = { supporting = true, dissenting = true, implementation = true }
local LABEL_MAX = 60        -- characters; labels are dropdown options
local SUMMARY_MAX = 80      -- words; the first paragraph is reused as the summary
local MIN_RESPONSES, MAX_RESPONSES = 3, 8

local stringify = pandoc.utils.stringify

local function words(s)
  local n = 0
  for _ in s:gmatch("%S+") do n = n + 1 end
  return n
end

function Pandoc(doc)
  local errors, warnings = {}, {}
  local function err(fmt, ...) table.insert(errors, string.format(fmt, ...)) end
  local function warn(fmt, ...) table.insert(warnings, string.format(fmt, ...)) end

  local seen = {}
  local concern, concern_label, n_responses = nil, nil, 0
  local response = nil
  local expect_summary = false

  local function close_concern()
    if concern then
      if n_responses == 0 then
        err("concern '%s' has no responses (#### headings)", concern_label)
      elseif n_responses < MIN_RESPONSES or n_responses > MAX_RESPONSES then
        warn("concern '%s' has %d responses (expected %d-%d)",
             concern_label, n_responses, MIN_RESPONSES, MAX_RESPONSES)
      end
    end
    concern, concern_label, n_responses, response = nil, nil, 0, nil
  end

  local function check_id(kind, text, id)
    if id == "" then
      err("%s '%s' has no {#id} at the end of its heading", kind, text)
    elseif not id:match("^[a-z0-9][a-z0-9-]*$") then
      err("%s id '#%s' should use only lower-case letters, digits and hyphens", kind, id)
    elseif seen[id] then
      err("id '#%s' is used more than once", id)
    end
    seen[id] = true
  end

  for _, b in ipairs(doc.blocks) do
    if expect_summary then
      expect_summary = false
      if b.t ~= "Para" then
        err("response '%s' should start with a paragraph that states the position", response)
      elseif words(stringify(b)) > SUMMARY_MAX then
        warn("first paragraph of response '%s' is %d words; it is reused as the summary (aim for under %d)",
             response, words(stringify(b)), SUMMARY_MAX)
      end
    end

    if b.t == "Header" then
      local text = stringify(b.content)
      local id = b.identifier

      if b.level == 1 then
        err("level-1 heading '%s': put the title in the front matter and start areas at ##", text)
      elseif b.level == 2 then
        close_concern()
      elseif b.level == 3 then
        close_concern()
        check_id("concern", text, id)
        concern, concern_label = (id ~= "" and id or text), text
      elseif b.level == 4 then
        check_id("response", text, id)
        if not concern then
          err("response '%s' is not inside a concern (### heading)", text)
        end
        n_responses = n_responses + 1
        response = text
        expect_summary = true
        if utf8.len(text) > LABEL_MAX then
          warn("response label '%s' is %d characters; it is a dropdown option (aim for under %d)",
               text, utf8.len(text), LABEL_MAX)
        end
      elseif b.level == 5 then
        if not PARTS[text:lower()] then
          err("heading '##### %s' should be Supporting, Dissenting or Implementation", text)
        end
        if not response then
          err("'##### %s' is not inside a response (#### heading)", text)
        end
      else
        err("heading '%s' is level %d; policy sets use levels 2 to 5", text, b.level)
      end
    end
  end
  close_concern()
  if expect_summary then
    err("response '%s' has no text", response)
  end

  -- Reference list placeholder, filled in by --citeproc (which runs after this filter).
  table.insert(doc.blocks, pandoc.Header(2, { pandoc.Str("References") }, pandoc.Attr("references")))
  table.insert(doc.blocks, pandoc.Div({}, pandoc.Attr("refs")))

  -- Report without aborting, so that citeproc still runs and missing citations are
  -- reported in the same pass. tools/build.py fails the set on any "policy: error:".
  for _, w in ipairs(warnings) do io.stderr:write("policy: warning: " .. w .. "\n") end
  for _, e in ipairs(errors) do io.stderr:write("policy: error: " .. e .. "\n") end
  return doc
end
