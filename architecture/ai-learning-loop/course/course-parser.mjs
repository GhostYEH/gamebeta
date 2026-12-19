import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { readCourseInput } from './readers/index.mjs';
import { parseCourse } from './parse-deterministic.mjs';
import { projectCourseSpecToPlan } from './plan-projection.mjs';
import { validateCourseSpec } from './schema-validator.mjs';
import { prepareTopic } from './topic-material.mjs';
import { designPlayableLesson } from './playable-lesson.mjs';

const MODULE_DIR = path.dirname(fileURLToPath(import.meta.url));
const LOOP_ROOT = path.resolve(MODULE_DIR, '..');
const REPO_ROOT = path.resolve(LOOP_ROOT, '..', '..');

const COURSE_SPEC_SCHEMA = JSON.parse(
  fs.readFileSync(path.join(LOOP_ROOT, 'schemas', 'course-spec.schema.json'), 'utf8'),
);

export { readCourseInput, parseCourse };

/**
 * CourseSpec 1.0 → Learning Plan V2 → Learning Design 1.0 投影。
 * 返回 plan / design / audit / deterministic / validation；不新建第二套设计合同。
 */
export function buildDesignFromCourseSpec(courseSpec, options = {}) {
  const projected = projectCourseSpecToPlan(courseSpec, options);
  return {
    plan: projected.plan,
    design: projected.design,
    audit: projected.audit,
    deterministic: projected.deterministic,
    validation: projected.validation,
  };
}

function writeJson(filePath, data) {
  fs.mkdirSync(path.dirname(filePath), { recursive: true });
  fs.writeFileSync(filePath, `${JSON.stringify(data, null, 2)}\n`, 'utf8');
}

/**
 * 完整流水线：读取输入 → 解析 CourseSpec → 投影 Plan V2 / Learning Design → 落盘五份产物。
 */
export async function runPipeline(args = {}, options = {}) {
  if (!args.input) throw new Error('缺少 --input <课程资料路径或目录>');

  const read = readCourseInput(args.input, options);
  let topicMaterial;
  if (options.topicOnly) {
    topicMaterial = await prepareTopic(args.courseName || read.sourceText.trim(), options);
    if (!topicMaterial.text) {
      const status = topicMaterial.llm?.status;
      throw Object.assign(new Error(status === 'blocked'
        ? '模型网关拒绝了凭据。此主题可以上传课程资料后用规则模式生成。'
        : '该主题需要可用的模型或一份课程资料。请上传资料，或试试「摆长如何影响单摆周期」。'),
      { code: status === 'blocked' ? 'llm_blocked' : 'topic_material_needed' });
    }
    const generated = path.join(args.out || path.dirname(args.input), 'topic-material.md');
    fs.mkdirSync(path.dirname(generated), { recursive: true });
    fs.writeFileSync(generated, topicMaterial.text, 'utf8');
    Object.assign(read, readCourseInput(generated));
  }
  const spec = await parseCourse(
    {
      ...read,
      courseName: args.courseName,
      subject: args.subject,
      subjectArea: args.subjectArea,
      educationLevel: args.educationLevel,
      language: args.language,
      courseId: args.courseId,
      documentTypeLabel: args.documentTypeLabel,
    },
    // In a playable course the director performs the enrichment. Don't spend
    // a separate completion on objectives whose text the parser never consumes.
    { topicOnly: options.topicOnly, useLlm: !options.makePlayable && !options.topicOnly && options.useLlm === true, timeoutMs: options.timeoutMs },
  );

  if (topicMaterial?.llm) {
    const { status,attempts,requested,received,...details } = topicMaterial.llm;
    Object.assign(spec.parseMetadata, {
      llmStatus: status, llmUsed: status === 'done', deterministic: status !== 'done',
      llm: { provider: 'gateway', ...details },
    });
    if (status !== 'done') spec.parseMetadata.warnings.push('模型未返回可用提纲，使用匹配的本地实验课程。');
    else if (received < requested) {
      spec.parseMetadata.warnings.push(`补写后仍有重复或缺项，使用通过校验的 ${received} 个知识点备课。`);
    }
    if (topicMaterial.review?.status==='unavailable') spec.parseMetadata.warnings.push('学科校对暂不可用，请复核自动生成的知识点。');
  }
  const sourceDuration = Number(/(?:课时|时长|duration)\s*[:：]\s*(\d{1,3})\s*(?:分钟|min)/i.exec(read.sourceText)?.[1]);
  const duration = options.duration ?? topicMaterial?.duration ?? (sourceDuration || undefined);
  let built = buildDesignFromCourseSpec(spec, { sourceText: read.sourceText, duration });

  const specCheck = validateCourseSpec(spec, COURSE_SPEC_SCHEMA);

  // structureReady：patch/全量输入都要求至少识别到 1 章 1 个知识点（不要求完整 Plan V2 通过）。
  // usableForWorldGeneration：只有结构就绪且 Plan/Design 校验全部通过，才允许拿去生成世界；否则编排层应拒绝，避免生成空世界。
  const structureReady = spec.chapters.length >= 1 && spec.topics.length >= 1;
  const validDesign = result => structureReady && result.validation.schemaOk && result.validation.designPlanOk;

  const outDir = args.out || path.join(LOOP_ROOT, 'build', spec.courseId);
  const teaching = options.makePlayable && validDesign(built)
    ? await designPlayableLesson(spec, {
      duration: built.design.basicInformation.estimatedDuration,
      lessonPath: options.lessonPath,
      expedition:options.expedition,
      useLlm: options.useLlm && (!options.topicOnly || spec.parseMetadata.llmStatus === 'done'),
      progress: agents => writeJson(path.join(outDir, 'agents.json'), agents),
    })
    : null;
  if (teaching && options.useLlm && !options.topicOnly) {
    const used = teaching.source === 'model';
    const blocked = teaching.calls.some(c => c.status === 'blocked');
    Object.assign(spec.parseMetadata, {
      llmStatus: used ? 'done' : blocked ? 'blocked' : 'unavailable',
      llmUsed: used, deterministic: !used,
      llm: { provider: 'gateway', model: teaching.calls.find(c => c.model)?.model ?? null,
        errorCode: used ? null : blocked ? 'invalid_api_key' : 'teaching_agents_failed' },
    });
  }
  // The first projection is a cheap material gate. Publish and validate the
  // actual schedule chosen by the teaching team, including any local repairs.
  if (teaching) built=buildDesignFromCourseSpec(spec,{sourceText:read.sourceText,duration,teaching});
  const validLearningDesign=validDesign(built);
  const usableForWorldGeneration = validLearningDesign && (!options.makePlayable || Boolean(teaching?.practice));
  const schedule=teaching?.studio?.plan;
  if (teaching) writeJson(path.join(outDir, 'playable-lesson.json'), teaching);
  writeJson(path.join(outDir, 'course-spec.json'), spec);
  writeJson(path.join(outDir, 'course-input-report.json'), {
    inputMode: read.inputMode,
    documents: read.documents,
    warnings: read.warnings,
    totalChars: read.sourceText.length,
  });
  writeJson(path.join(outDir, 'learning-plan.json'), built.plan);
  writeJson(path.join(outDir, 'learning-design.json'), built.design);

  const parseReport = {
    courseId: spec.courseId,
    courseName: spec.courseName,
    chapters: spec.chapters.length,
    topics: spec.topics.length,
    objectives: spec.learningObjectives.length,
    structureReady,
    usableForWorldGeneration,
    missingInformation: spec.missingInformation,
    warnings: spec.parseMetadata.warnings,
    deterministic: spec.parseMetadata.deterministic,
    llmUsed: spec.parseMetadata.llmUsed,
    llmStatus: spec.parseMetadata.llmStatus,
    llm: spec.parseMetadata.llm,
    outline:topicMaterial?.llm && {attempts:topicMaterial.llm.attempts,requested:topicMaterial.llm.requested,received:topicMaterial.llm.received,review:topicMaterial.review},
    teaching: teaching ? { source: teaching.source, usage: teaching.usage, agents: teaching.agents, calls: teaching.calls,
      plan:schedule && {...schedule,extra:undefined,extensionCount:schedule.extra.length,
        focus:teaching.studio.facts.find(f=>f.id===schedule.focusId)?.title} } : null,
    validation: {
      courseSpecOk: specCheck.ok,
      courseSpecErrors: specCheck.errors,
      planSchemaOk: built.validation.schemaOk,
      planSchemaErrors: built.validation.schemaErrors,
      designPlanOk: built.validation.designPlanOk,
      designPlanErrors: options.makePlayable && validLearningDesign && !teaching?.practice
        ? ['资料中的事实不足以编成一项可执行实践，请补充两条以上带解释的知识点。']
        : built.validation.validationErrors,
    },
    audit: {
      status: built.audit.status,
      errors: built.audit.errors.length,
      warnings: built.audit.warnings.length,
      checks: built.audit.checks.length,
    },
  };
  writeJson(path.join(outDir, 'parse-report.json'), parseReport);

  return { spec, built, parseReport, outDir, read };
}

function parseCliFlags(argv) {
  const flags = {};
  for (let index = 0; index < argv.length; index += 1) {
    const token = argv[index];
    if (!token.startsWith('--')) continue;
    const key = token.slice(2);
    const next = argv[index + 1];
    if (next && !next.startsWith('--')) {
      flags[key] = next;
      index += 1;
    } else {
      flags[key] = true;
    }
  }
  return flags;
}

async function main() {
  const flags = parseCliFlags(process.argv.slice(2));
  const args = {
    input: flags.input,
    out: flags.out,
    courseName: flags['course-name'],
    subject: flags.subject,
    subjectArea: flags['subject-area'],
    educationLevel: flags['education-level'] || flags.level,
    language: flags.language,
    courseId: flags['course-id'],
    documentTypeLabel: flags['document-type'],
  };
  const options = {
    useLlm: flags['use-llm'] === true,
    topicOnly: flags['topic-only'] === true,
    makePlayable: flags['make-playable'] === true,
    duration: flags.duration ? Number(flags.duration) : undefined,
    lessonPath: flags['lesson-path'],
    expedition:flags.expedition===true,
  };

  const started = Date.now();
  try {
    const result = await runPipeline(args, options);
    const elapsedMs = Date.now() - started;
    const summary = {
      ok: true,
      courseId: result.spec.courseId,
      outDir: result.outDir,
      chapters: result.parseReport.chapters,
      topics: result.parseReport.topics,
      objectives: result.parseReport.objectives,
      structureReady: result.parseReport.structureReady,
      usableForWorldGeneration: result.parseReport.usableForWorldGeneration,
      audit: result.parseReport.audit,
      validation: result.parseReport.validation,
      elapsedMs,
    };
    if (flags.json) {
      console.log(JSON.stringify(summary, null, 2));
    } else {
      console.log(`课程解析完成：${result.spec.courseName}（${result.spec.courseId}）`);
      console.log(`产物目录：${result.outDir}`);
      console.log(`章节 ${summary.chapters}，知识点 ${summary.topics}，目标 ${summary.objectives}，耗时 ${elapsedMs} ms`);
    }
    process.exit(0);
  } catch (error) {
    console.error(`[course-parser] ${error.message}`);
    if (flags.json) {
      console.log(JSON.stringify({ ok: false, error: error.message, code: error.code }, null, 2));
    }
    process.exit(1);
  }
}

// 仅在作为 CLI 入口执行时启动；被其他模块 import 时不自动运行。
const invokedDirectly = process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url);
if (invokedDirectly) {
  await main();
}
