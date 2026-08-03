export default {
  endOfLine: 'auto',
  jsxSingleQuote: true,
  proseWrap: 'never',
  singleQuote: true,
  trailingComma: 'all',
  overrides: [
    {
      files: '**/*.md',
      options: {
        printWidth: Number.POSITIVE_INFINITY,
      },
    },
  ],
};
