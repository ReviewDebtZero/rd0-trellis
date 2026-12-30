import aiGuard from 'eslint-plugin-ai-guard';
import tseslint from 'typescript-eslint';
const g = aiGuard.default ?? aiGuard;
export default [{ files: ['**/*.{ts,tsx,mts,cts,js,jsx,mjs,cjs}'], languageOptions: { parser: tseslint.parser, parserOptions: { ecmaVersion: 'latest', sourceType: 'module', ecmaFeatures: { jsx: true } } } }, g.configs['flat/recommended']];
