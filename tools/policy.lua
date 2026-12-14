--[[
Pandoc Lua filter for policy sets.

Checks the heading structure of a policy.md file and adds a reference list
placeholder at the end so that citeproc has somewhere to put the bibliography.

  ##     area                 (no id needed)
  ###    concern   {#id}      (id required)
  ####   response  {#id}      (id required; first block should be a paragraph)
  #####  Supporting | Dissenting | Implementation

Nothing here stops the build: a page that mostly works is more useful than no
page. Each problem is reported on stderr as "policy: warning: ...", which
tools/build.py collects. Where a problem would break the page, the filter
patches over it: a missing or repeated id gets a stand-in so the dropdown still
works. Stand-in ids are not stable, so the warning says to add a real one.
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

local function slug(s)
  s = s:lower():gsub("[^a-z0-9]+", "-"):gsub("^-+", ""):gsub("-+$", "")
  return s ~= "" and s or "item"
end

function Pandoc(doc)
  local warnings = {}
  local function warn(fmt, ...) table.insert(warnings, string.format(fmt, ...)) end

  local seen = {}
  local concern_label, n_responses = nil, 0
  local response = nil
  local expect_summary = false

  local function close_concern()
    if concern_label then
      if n_responses == 0 then
        warn("concern '%s' has no responses (#### headings), so it has nothing to choose", concern_label)
      elseif n_responses < MIN_RESPONSES or n_responses > MAX_RESPONSES then
        warn("concern '%s' has %d responses (expected %d-%d)",
             concern_label, n_responses, MIN_RESPONSES, MAX_RESPONSES)
      end
    end
    concern_label, n_responses, response = nil, 0, nil
  end

  -- Returns the id to use: the author's, or a stand-in if it is missing or taken.
  local function settle_id(kind, text, id)
    local use = id
    if id == "" then
      use = "auto-" .. slug(text)
      warn("%s '%s' has no {#id}; add one (a stand-in is used for now, and choices saved against it will not survive edits)",
           kind, text)
    elseif not id:match("^[a-z0-9][a-z0-9-]*$") then
      warn("%s id '#%s' should use only lower-case letters, digits and hyphens", kind, id)
    end
    if seen[use] then
      local n = 2
      while seen[use .. "-" .. n] do n = n + 1 end
      if id ~= "" then
        warn("id '#%s' is used more than once; '%s' gets '#%s-%d' for now", id, text, use, n)
      end
      use = use .. "-" .. n
    end
    seen[use] = true
    return use
  end

  for i, b in ipairs(doc.blocks) do
    if expect_summary then
      expect_summary = false
      if b.t ~= "Para" then
        warn("response '%s' should start with a paragraph that states the position (it is used as the summary)", response)
      elseif words(stringify(b)) > SUMMARY_MAX then
        warn("first paragraph of response '%s' is %d words; it is reused as the summary (aim for under %d)",
             response, words(stringify(b)), SUMMARY_MAX)
      end
    end

    if b.t == "Header" then
      local text = stringify(b.content)

      if b.level == 1 then
        warn("level-1 heading '%s': put the title in the front matter and start areas at ##", text)
      elseif b.level == 2 then
        close_concern()
      elseif b.level == 3 then
        close_concern()
        b.identifier = settle_id("concern", text, b.identifier)
        doc.blocks[i] = b
        concern_label = text
      elseif b.level == 4 then
        b.identifier = settle_id("response", text, b.identifier)
        doc.blocks[i] = b
        if not concern_label then
          warn("response '%s' is not inside a concern (### heading), so it will not appear in a dropdown", text)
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
          warn("heading '##### %s' should be Supporting, Dissenting or Implementation", text)
        end
        if not response then
          warn("'##### %s' is not inside a response (#### heading)", text)
        end
      else
        warn("heading '%s' is level %d; policy sets use levels 2 to 5", text, b.level)
      end
    end
  end
  close_concern()
  if expect_summary then
    warn("response '%s' has no text", response)
  end

  -- Reference list placeholder, filled in by --citeproc (which runs after this filter).
  table.insert(doc.blocks, pandoc.Header(2, { pandoc.Str("References") }, pandoc.Attr("references")))
  table.insert(doc.blocks, pandoc.Div({}, pandoc.Attr("refs")))

  for _, w in ipairs(warnings) do io.stderr:write("policy: warning: " .. w .. "\n") end
  return doc
end
