import { Injectable, BadRequestException } from '@nestjs/common';

export interface VariableRef {
  raw: string; // "{{ trigger.from }}"
  scope: string; // "trigger"
  key: string; // "from"
}

@Injectable()
export class InterpolatorService {
  // Regex stricte autorisant uniquement la notation {{ scope.key }}
  // Aucun eval, aucune exécution de code arbitraire
  private readonly VARIABLE_REGEX = /\{\{\s*([a-zA-Z0-9_]+)\.([a-zA-Z0-9_]+)\s*\}\}/g;
  private readonly GENERIC_BRACE_REGEX = /\{\{.*?\}\}/g;

  /**
   * Extrait toutes les références de variables valides dans un template
   */
  extractVariables(template: string): VariableRef[] {
    const results: VariableRef[] = [];
    const regex = new RegExp(this.VARIABLE_REGEX.source, 'g');
    let match: RegExpExecArray | null;

    while ((match = regex.exec(template)) !== null) {
      results.push({
        raw: match[0],
        scope: match[1],
        key: match[2],
      });
    }

    return results;
  }

  /**
   * Remplace les variables déclarées par leur valeur dans le contexte d'exécution.
   * Lève une exception déterministe si une clé demandée n'existe pas ou si une syntaxe interdite est détectée.
   */
  interpolateString(
    template: string,
    context: Record<string, Record<string, any>>,
    strict: boolean = true,
  ): string {
    const replaced = template.replace(this.VARIABLE_REGEX, (rawMatch, scope, key) => {
      const scopeData = context[scope];

      // Vérification stricte via hasOwnProperty pour interdire __proto__, constructor, etc.
      if (!scopeData || !Object.prototype.hasOwnProperty.call(scopeData, key)) {
        if (strict) {
          throw new BadRequestException(
            `Erreur d'interpolation : La variable '${rawMatch}' est introuvable. Portée '${scope}' ou clé '${key}' non déclarée.`,
          );
        }
        return '';
      }

      const val = scopeData[key];
      return val !== null && val !== undefined ? String(val) : '';
    });

    // En mode strict, vérifier qu'aucun bloc {{ ... }} non conforme / malveillant ne subsiste
    if (strict) {
      const invalidTokens = replaced.match(this.GENERIC_BRACE_REGEX);
      if (invalidTokens && invalidTokens.length > 0) {
        throw new BadRequestException(
          `Erreur de sécurité / syntaxe : Expression de variable invalide ou non autorisée : '${invalidTokens[0]}'. Seul le format '{{ scope.key }}' est permis.`,
        );
      }
    }

    return replaced;
  }

  /**
   * Résout récursivement toutes les valeurs d'un dictionnaire de paramètres (strings, arrays, objets)
   */
  interpolateObject<T = any>(
    obj: T,
    context: Record<string, Record<string, any>>,
    strict: boolean = true,
  ): T {
    if (typeof obj === 'string') {
      return this.interpolateString(obj, context, strict) as any;
    }

    if (Array.isArray(obj)) {
      return obj.map((item) => this.interpolateObject(item, context, strict)) as any;
    }

    if (obj !== null && typeof obj === 'object') {
      const result: Record<string, any> = {};
      for (const [k, v] of Object.entries(obj)) {
        result[k] = this.interpolateObject(v, context, strict);
      }
      return result as any;
    }

    return obj;
  }
}
