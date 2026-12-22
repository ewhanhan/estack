-- Reshape a Markdown message for pasting into a Microsoft Teams chat. md-to-teams runs it for both the HTML and the
-- plain-text output.
--
-- What a Teams paste did to plain pandoc HTML (screenshot, 2026-12-22):
--   * a code block inside a list item was moved to the end of the message;
--   * headings came through at body size, with no space between sections;
--   * tables of three or more columns wrapped long text into narrow cells;
--   * in-page "#anchor" links had nowhere to go;
--   * paragraphs lost their spacing, so consecutive paragraphs read as one block.
--
-- API reference: https://pandoc.org/lua-filters.html

-- Tested with pandoc 3.15. 3.8 added the --syntax-highlighting option that md-to-teams passes.
PANDOC_VERSION:must_be_at_least('3.8', 'md-to-teams needs pandoc %s or newer, but this is pandoc %s')

local utils = pandoc.utils

-- An empty paragraph: the one way found so far to keep a blank line in a Teams paste. Only the HTML output keeps it;
-- other writers drop a raw HTML block, and plain text has blank lines between paragraphs already.
local function blank_line()
  return pandoc.RawBlock('html', '<p>&nbsp;</p>')
end

-- A paragraph that is only bold text, as every heading becomes: a title, which stays against what follows it.
local function is_title(block)
  if block.t ~= 'Para' or #block.content ~= 1 then
    return false
  end
  local only = block.content[1]
  return only.t == 'Strong' or (only.t == 'Emph' and #only.content == 1 and only.content[1].t == 'Strong')
end

local function is_code_block(block)
  return block.t == 'CodeBlock'
end

local function holds_code(item)
  return item:find_if(is_code_block) ~= nil
end

-- A list whose items hold code becomes top-level paragraphs, each starting with its marker, so every code block
-- stays under its item. The default typewise traversal reaches a nested list before the list around it, so an inner
-- list is already flat when the outer one is checked.
local function flatten(items, marker_of)
  if items:find_if(holds_code) == nil then
    return nil
  end
  local out = pandoc.Blocks({})
  for index, item in ipairs(items) do
    local rest = item:clone()
    local first = rest:remove(1)
    if first.t == 'Para' or first.t == 'Plain' then
      out:insert(pandoc.Para(pandoc.Inlines({ marker_of(index), pandoc.Space() }) .. first.content))
    else
      out:insert(pandoc.Para({ marker_of(index) }))
      out:insert(first)
    end
    out:extend(rest)
  end
  return out
end

local function cell_text(cell)
  return utils.blocks_to_inlines(cell)
end

return {
  -- Teams has no page to jump to, so an in-page link keeps only its text, in bold.
  Link = function (link)
    if link.target:sub(1, 1) == '#' then
      return pandoc.Strong(link.content)
    end
  end,

  -- A section title is a bold line, and a lower-level one bold italic. The Pandoc function below puts a blank line
  -- before it.
  Header = function (header)
    if header.level <= 2 then
      return pandoc.Para({ pandoc.Strong(header.content) })
    end
    return pandoc.Para({ pandoc.Emph({ pandoc.Strong(header.content) }) })
  end,

  -- A row of a wide table becomes one list item: the first cell in bold, then "Header: value" per other cell, each
  -- on its own line.
  Table = function (tbl)
    local simple = utils.to_simple_table(tbl)
    if #simple.aligns <= 2 then
      return nil
    end
    if simple.headers:find_if(function (cell) return #cell > 0 end) == nil then
      error('a table of ' .. #simple.aligns .. ' columns has no header row to label its cells with: add one', 0)
    end
    local items = simple.rows:map(function (row)
      local line = pandoc.Inlines({ pandoc.Strong(cell_text(row[1])) })
      for column = 2, #row do
        line:insert(pandoc.LineBreak())
        line:extend(cell_text(simple.headers[column]))
        line:extend({ pandoc.Str(':'), pandoc.Space() })
        line:extend(cell_text(row[column]))
      end
      return pandoc.Blocks({ pandoc.Plain(line) })
    end)
    return pandoc.BulletList(items)
  end,

  OrderedList = function (list)
    return flatten(list.content, function (index)
      return pandoc.Strong(tostring(list.start + index - 1) .. '.')
    end)
  end,

  BulletList = function (list)
    return flatten(list.content, function ()
      return pandoc.Str('•')
    end)
  end,

  -- A blank line goes before every top-level paragraph but the first, except a body paragraph right under a title. A
  -- title always gets one. A list, table or code block gets none, so it stays against the line that introduces it.
  -- The typewise traversal calls this last, after headings, tables and lists have become paragraphs.
  Pandoc = function (doc)
    local spaced = pandoc.Blocks({})
    for index, block in ipairs(doc.blocks) do
      local under_a_title = index > 1 and is_title(doc.blocks[index - 1]) and not is_title(block)
      if index > 1 and block.t == 'Para' and not under_a_title then
        spaced:insert(blank_line())
      end
      spaced:insert(block)
    end
    doc.blocks = spaced
    return doc
  end,
}
