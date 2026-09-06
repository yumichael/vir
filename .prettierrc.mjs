export default {
  endOfLine: 'auto',
  jsxSingleQuote: true,
  singleQuote: true,
  trailingComma: 'all',
  overrides: [
    {
      files: ['**/*.jsonc', '**/.vscode/*.json'],
      options: {
        parser: 'jsonc',
      },
    },
  ],
};
