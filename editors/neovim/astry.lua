vim.filetype.add({ extension = { ay = "astry" } })

vim.api.nvim_create_autocmd("User", {
    pattern = "TSUpdate",
    callback = function()
        require("nvim-treesitter.parsers").astry = {
            install_info = {
                url = "https://github.com/Censera/tree-sitter-astry",
                queries = "queries",
            },
        }
    end,
})

vim.api.nvim_create_autocmd("FileType", {
    pattern = "astry",
    callback = function()
        vim.bo.commentstring = "// %s"
        vim.bo.expandtab = true
        vim.bo.shiftwidth = 4
        vim.bo.tabstop = 4
        vim.bo.cindent = true
        vim.bo.cinoptions = "+0,(s,m1,j1,J1,L0"
        pcall(vim.treesitter.start)
    end,
})
