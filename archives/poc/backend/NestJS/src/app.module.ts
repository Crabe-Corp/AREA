import { Module } from '@nestjs/common';
import { AboutController } from './about/about.controller';
import { AboutService } from './about/about.service';
import { InterpolatorService } from './engine/interpolator.service';
import { WorkflowEngineService } from './engine/workflow-engine.service';
import { WorkflowValidatorService } from './engine/workflow-validator.service';
import { ServiceRegistry } from './services-registry/registry.service';
import { WorkflowsController } from './workflows/workflows.controller';
import { WorkflowsService } from './workflows/workflows.service';

@Module({
  imports: [],
  controllers: [AboutController, WorkflowsController],
  providers: [
    ServiceRegistry,
    AboutService,
    InterpolatorService,
    WorkflowValidatorService,
    WorkflowEngineService,
    WorkflowsService,
  ],
  exports: [ServiceRegistry, WorkflowEngineService, WorkflowValidatorService],
})
export class AppModule {}
