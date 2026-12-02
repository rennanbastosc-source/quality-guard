/**
 * Regras ESLint 9 (flat config) do Quality Guard:
 *  - Complexidade ciclomática <= 15 em todo código-fonte (AST real)
 *  - Ratchet explícito por arquivo legado (nunca `eslint-disable` infinito)
 *  - Bloqueio AST de `vi.mock`/`jest.mock` em módulos de banco (string ou template literal)
 *
 * Uso no `eslint.config.mjs` do seu projeto:
 *   import { qualityRules } from './eslint.quality-rules.mjs';
 *   export default defineConfig([
 *     ...tseslint.configs.recommended,
 *     ...qualityRules({
 *       sourceFiles: ['src/**\/*.{ts,tsx}'],
 *       testFiles: ['tests/**\/*.{ts,tsx}', '**\/*.{test,spec}.{ts,tsx}'],
 *       legacyMaxByFile: { 'src/legacy/big.ts': 28 },
 *     }),
 *   ]);
 */

export const DEFAULT_DB_MOCK_RX =
  /(\/|^)(db|prisma|database|drizzle)(\/index)?(\.[cm]?[jt]sx?)?$/;

export function qualityRules({
  sourceFiles = ['src/**/*.{ts,tsx,js,jsx}'],
  testFiles = ['**/tests/**/*.{ts,tsx,js,jsx}', '**/*.{test,spec}.{ts,tsx,js,jsx}'],
  maxComplexity = 15,
  legacyMaxByFile = {},
  dbMockRegex = DEFAULT_DB_MOCK_RX,
} = {}) {
  const configs = [
    {
      files: sourceFiles,
      rules: {
        complexity: ['error', { max: maxComplexity }],
      },
    },
    ...Object.entries(legacyMaxByFile).map(([file, max]) => ({
      files: [file],
      rules: {
        complexity: ['error', { max }],
      },
    })),
  ];

  if (testFiles.length > 0 && dbMockRegex) {
    const rx = dbMockRegex.toString();
    configs.push({
      files: testFiles,
      rules: {
        'no-restricted-syntax': [
          'error',
          {
            selector: `CallExpression[callee.object.name=/^(vi|jest)$/][callee.property.name=/^(mock|doMock)$/][arguments.0.value=${rx}]`,
            message:
              'Não mocke o módulo de banco; use banco real em memória (:memory:/PGlite).',
          },
          {
            selector: `CallExpression[callee.object.name=/^(vi|jest)$/][callee.property.name=/^(mock|doMock)$/][arguments.0.type="TemplateLiteral"][arguments.0.quasis.0.value.raw=${rx}]`,
            message:
              'Não mocke o módulo de banco; use banco real em memória (:memory:/PGlite).',
          },
        ],
      },
    });
  }

  return configs;
}
