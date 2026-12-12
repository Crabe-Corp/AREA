import { BadRequestException } from '@nestjs/common';
import { InterpolatorService } from './interpolator.service';

describe('InterpolatorService (Hypothèse Interpolation Sécurisée)', () => {
  let interpolator: InterpolatorService;

  beforeEach(() => {
    interpolator = new InterpolatorService();
  });

  it('devrait extraire correctement toutes les variables déclarées', () => {
    const template = 'Bonjour {{ trigger.name }}, alerte {{ trigger.level }} sur {{ node_1.host }} !';
    const vars = interpolator.extractVariables(template);

    expect(vars).toHaveLength(3);
    expect(vars[0]).toEqual({ raw: '{{ trigger.name }}', scope: 'trigger', key: 'name' });
    expect(vars[1]).toEqual({ raw: '{{ trigger.level }}', scope: 'trigger', key: 'level' });
    expect(vars[2]).toEqual({ raw: '{{ node_1.host }}', scope: 'node_1', key: 'host' });
  });

  it('devrait interpoler correctement les chaînes avec le contexte', () => {
    const template = 'Ticket reçu de {{ trigger.from }} : {{ trigger.subject }}';
    const context = {
      trigger: {
        from: 'alice@epitech.eu',
        subject: 'Demande urgente de support',
      },
    };

    const result = interpolator.interpolateString(template, context);
    expect(result).toBe('Ticket reçu de alice@epitech.eu : Demande urgente de support');
  });

  it('devrait lever une exception déterministe si une variable n’est pas trouvée (mode strict)', () => {
    const template = 'Valeur : {{ trigger.unknown_key }}';
    const context = {
      trigger: {
        existing_key: 'ok',
      },
    };

    expect(() => interpolator.interpolateString(template, context, true)).toThrow(
      BadRequestException,
    );
  });

  it('ne doit JAMAIS exécuter de code arbitraire et rejeter les injections JS ou accès prototypes', () => {
    const context = {
      trigger: {
        safe_key: 'hello',
      },
    };

    // 1. Injection avec appel de fonction
    const callInjection = 'Résultat : {{ trigger.process.exit(1) }}';
    expect(() => interpolator.interpolateString(callInjection, context, true)).toThrow(
      BadRequestException,
    );

    // 2. Accès direct prototype __proto__
    const protoInjection = 'Résultat : {{ trigger.__proto__ }}';
    expect(() => interpolator.interpolateString(protoInjection, context, true)).toThrow(
      BadRequestException,
    );

    // 3. Accès constructor
    const constructorInjection = 'Résultat : {{ trigger.constructor }}';
    expect(() => interpolator.interpolateString(constructorInjection, context, true)).toThrow(
      BadRequestException,
    );
  });

  it('devrait interpoler récursivement un objet de paramètres complexe', () => {
    const params = {
      channel: 'general',
      tags: ['#urgent', '{{ trigger.priority }}'],
      metadata: {
        sender: '{{ trigger.from }}',
        count: 42,
      },
    };

    const context = {
      trigger: {
        priority: 'P1',
        from: 'ops@company.com',
      },
    };

    const resolved = interpolator.interpolateObject(params, context);

    expect(resolved.channel).toBe('general');
    expect(resolved.tags).toEqual(['#urgent', 'P1']);
    expect(resolved.metadata.sender).toBe('ops@company.com');
    expect(resolved.metadata.count).toBe(42);
  });
});
