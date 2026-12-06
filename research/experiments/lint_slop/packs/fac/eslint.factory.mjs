import factory from '@factory/eslint-plugin';
import tsparser from '@typescript-eslint/parser';
const F = factory.default ?? factory;
const rules = Object.fromEntries(Object.entries(F.configs.recommended.rules).filter(([k]) => k.startsWith('@factory/')));
export default [{ files: ['**/*.{ts,tsx,mts,cts,js,jsx,mjs,cjs}'], plugins: { '@factory': F }, languageOptions: { parser: tsparser, parserOptions: { ecmaVersion: 'latest', sourceType: 'module', ecmaFeatures: { jsx: true } } }, rules }];
