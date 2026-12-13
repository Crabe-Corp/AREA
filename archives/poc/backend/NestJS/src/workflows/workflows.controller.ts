import { Body, Controller, Get, Param, Post } from '@nestjs/common';
import { ApiOperation, ApiResponse, ApiTags } from '@nestjs/swagger';
import { CreateWorkflowDto, TriggerExecutionDto } from './dto/workflow.dto';
import { WorkflowsService } from './workflows.service';

@ApiTags('Workflows')
@Controller('api/workflows')
export class WorkflowsController {
  constructor(private readonly workflowsService: WorkflowsService) {}

  @Get()
  @ApiOperation({ summary: 'Lister tous les workflows enregistrés' })
  getAll() {
    return this.workflowsService.getAllWorkflows();
  }

  @Get(':id')
  @ApiOperation({ summary: 'Récupérer un workflow par son ID' })
  getOne(@Param('id') id: string) {
    return this.workflowsService.getWorkflow(id);
  }

  @Post()
  @ApiOperation({
    summary: 'Créer et valider structurellement un workflow',
    description: 'Vérifie les contraintes structurelles (max 1 condition, 2 branches terminales sans fusion, clés existantes).',
  })
  @ApiResponse({ status: 201, description: 'Workflow valide et enregistré.' })
  @ApiResponse({ status: 400, description: 'Erreurs de validation structurelle.' })
  create(@Body() dto: CreateWorkflowDto) {
    return this.workflowsService.saveWorkflow(dto as any);
  }

  @Post(':id/execute')
  @ApiOperation({
    summary: 'Déclencher l’exécution d’un workflow avec un payload initial',
    description: 'Exécute la chaîne linéaire, évalue la condition et résout dynamiquement les variables {{ ... }}.',
  })
  execute(@Param('id') id: string, @Body() dto: TriggerExecutionDto) {
    return this.workflowsService.runWorkflow(id, dto.payload);
  }
}
