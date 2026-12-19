import json
import copy

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from rest_framework import status
from rest_framework.parsers import JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError as ApiValidationError
from rest_framework.views import APIView

from apps.accounts.permissions import IsContentManager
from apps.assessments.models import Assessment, AssessmentAttempt, GuestAssessmentAttempt, MCQOption, MCQQuestion
from apps.assessments.services import validate_assessment_publication
from apps.core.models import AdminAuditLog
from apps.core.html_safety import sanitize_rich_text
from apps.projects.models import MiniProject
from .admin_serializers import (
    AdminAssessmentSerializer,
    AdminCodeExampleSerializer,
    AdminContentBlockSerializer,
    AdminInterviewQuestionSerializer,
    AdminMiniProjectSerializer,
    AdminPracticeExerciseSerializer,
    AdminStudyMaterialSerializer,
    AdminTopicSerializer,
)
from .models import (
    CodeExample,
    ContentBlock,
    Course,
    InterviewQuestion,
    Module,
    PracticeExercise,
    StudyMaterial,
    Topic,
)


COLLECTIONS = {
    "content_blocks": (
        ContentBlock,
        AdminContentBlockSerializer,
        {
            "block_type", "heading", "body", "programming_language", "source_code",
            "expected_output", "image_alt_text", "structured_data", "display_order",
        },
        "topic",
    ),
    "code_examples": (
        CodeExample,
        AdminCodeExampleSerializer,
        {
            "title", "description", "programming_language", "source_code", "sample_input",
            "expected_output", "explanation", "difficulty", "display_order",
        },
        "topic",
    ),
    "interview_questions": (
        InterviewQuestion,
        AdminInterviewQuestionSerializer,
        {
            "question", "short_answer", "detailed_answer", "difficulty", "question_type",
            "programming_language", "code_example", "expected_output", "explanation",
            "tags", "is_important", "display_order",
        },
        "topic",
    ),
    "practice_exercises": (
        PracticeExercise,
        AdminPracticeExerciseSerializer,
        {
            "title", "problem_statement", "requirements", "difficulty", "programming_language",
            "sample_input", "expected_output", "hints", "solution_code",
            "solution_explanation", "display_order",
        },
        "topic",
    ),
    "study_materials": (
        StudyMaterial,
        AdminStudyMaterialSerializer,
        {
            "title", "description", "resource_type", "external_url", "display_order",
        },
        "topic",
    ),
    "projects": (
        MiniProject,
        AdminMiniProjectSerializer,
        {
            "title", "slug", "description", "problem_statement", "requirements",
            "technologies", "instructions", "source_code", "expected_result", "difficulty",
            "estimated_duration", "display_order",
        },
        "course",
    ),
}

TOPIC_FIELDS = {
    "title", "slug", "introduction", "learning_objectives",
    "estimated_read_time_minutes", "requires_assessment",
}
TOPIC_READ_ONLY_FIELDS = {"id", "is_published", "ever_published", "has_content"}
RESOURCE_READ_ONLY_FIELDS = {
    "id", "topic", "course", "is_published", "ever_published", "image_url",
    "file_name", "image", "file",
}
QUESTION_FIELDS = {
    "question_text", "question_type", "difficulty", "programming_language",
    "code_snippet", "explanation", "marks", "display_order", "is_active",
}
QUESTION_READ_ONLY_FIELDS = {"id", "ever_published", "assessment"}
OPTION_FIELDS = {"option_text", "is_correct", "display_order"}
MAX_TOPIC_RESOURCES = 1000


def _audit(request, action, entity_type, entity_id, metadata=None):
    AdminAuditLog.objects.create(
        actor=request.user,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id),
        metadata=metadata or {},
    )


def _pending_editor_log(entity_type, entity_id):
    logs = AdminAuditLog.objects.filter(
        action=AdminAuditLog.Action.UPDATE,
        entity_type=entity_type,
        entity_id=str(entity_id),
        metadata__source="topic_editor",
    ).order_by("-id")
    for log in logs:
        if "pending_review" in log.metadata:
            if log.metadata.get("pending_review") and not log.metadata.get("pending_applied"):
                return log
            return None
    return None


def _record_pending_changes(request, instance, changes, entity_type=None):
    entity_type = entity_type or instance.__class__.__name__
    log = _pending_editor_log(entity_type, instance.pk)
    pending = dict(log.metadata.get("pending_changes", {})) if log else {}
    previous = dict(pending)
    for field, value in changes.items():
        if hasattr(value, "name"):
            value = value.name
        if value == getattr(instance, field):
            pending.pop(field, None)
        else:
            pending[field] = value
    if pending == previous and (log or not pending):
        return
    _audit(
        request,
        AdminAuditLog.Action.UPDATE,
        entity_type,
        instance.pk,
        {
            "source": "topic_editor",
            "pending_review": bool(pending),
            "pending_changes": pending,
        },
    )


def _apply_pending_changes(instance, location=None, entity_type=None):
    entity_type = entity_type or instance.__class__.__name__
    log = _pending_editor_log(entity_type, instance.pk)
    if log is None:
        return False
    changes = log.metadata.get("pending_changes", {})
    if changes:
        for field, value in changes.items():
            setattr(instance, field, value)
        _clean(instance, location or entity_type)
        instance.save(update_fields=[*changes.keys(), "updated_at"])
    log.metadata = {**log.metadata, "pending_applied": True}
    log.save(update_fields=["metadata", "updated_at"])
    return bool(changes)


def _stage_pending_deletion(request, instance):
    log = _pending_editor_log(instance.__class__.__name__, instance.pk)
    if log and log.metadata.get("pending_delete"):
        return
    _audit(
        request,
        AdminAuditLog.Action.UPDATE,
        instance.__class__.__name__,
        instance.pk,
        {
            "source": "topic_editor",
            "pending_review": True,
            "pending_delete": True,
        },
    )


def _is_pending_deletion(instance):
    log = _pending_editor_log(instance.__class__.__name__, instance.pk)
    return bool(log and log.metadata.get("pending_delete"))


def _apply_pending_deletion(instance):
    log = _pending_editor_log(instance.__class__.__name__, instance.pk)
    if log is None or not log.metadata.get("pending_delete"):
        return False
    instance.is_published = False
    instance.save(update_fields=["is_published", "updated_at"])
    AdminAuditLog.objects.create(
        actor=log.actor,
        action=AdminAuditLog.Action.ARCHIVE,
        entity_type=instance.__class__.__name__,
        entity_id=str(instance.pk),
        metadata={"source": "topic_editor", "soft_deleted": True, "reason": "topic_editor_reviewed_delete"},
    )
    log.metadata = {
        **log.metadata,
        "pending_applied": True,
    }
    log.save(update_fields=["metadata", "updated_at"])
    return True


def _read_payload(request):
    uploaded_json = request.data.get("payload")
    if uploaded_json is not None:
        try:
            payload = json.loads(uploaded_json) if isinstance(uploaded_json, str) else uploaded_json
        except (TypeError, json.JSONDecodeError) as error:
            raise ApiValidationError({"payload": f"Invalid JSON: {error}"}) from error
    else:
        payload = request.data
    if not isinstance(payload, dict):
        raise ApiValidationError({"detail": "Topic editor data must be a JSON object."})
    return payload


def _ensure_keys(data, allowed, location):
    if not isinstance(data, dict):
        raise ApiValidationError({location: "Expected an object."})
    unsupported = sorted(set(data) - allowed)
    if unsupported:
        raise ApiValidationError({
            location: f"Unsupported field(s): {', '.join(unsupported)}. Nothing was discarded."
        })


def _editor_topic(payload, topic):
    _ensure_keys(payload, {"format_version", "topic"}, "payload")
    if payload.get("format_version") != 1:
        raise ApiValidationError({"format_version": "Only topic editor format_version 1 is supported."})
    data = payload.get("topic")
    _ensure_keys(
        data,
        TOPIC_FIELDS | TOPIC_READ_ONLY_FIELDS | set(COLLECTIONS) | {"assessments"},
        "topic",
    )
    if data.get("id") not in (None, topic.pk, str(topic.pk)):
        raise ApiValidationError({"topic.id": "The imported topic does not match the selected topic."})
    missing = (set(COLLECTIONS) | {"assessments"}) - set(data)
    if missing:
        raise ApiValidationError({
            "topic": f"Include every resource collection in the complete-topic document: {', '.join(sorted(missing))}."
        })
    for collection in set(COLLECTIONS) | {"assessments"}:
        rows = data.get(collection)
        if not isinstance(rows, list):
            raise ApiValidationError({f"topic.{collection}": "Expected a list."})
        if len(rows) > MAX_TOPIC_RESOURCES:
            raise ApiValidationError({f"topic.{collection}": f"At most {MAX_TOPIC_RESOURCES} items are allowed."})
    return data


def _resource_queryset(collection, topic):
    model, _, _, parent = COLLECTIONS[collection]
    if parent == "course":
        return model.objects.filter(course=topic.module.course, topic=topic)
    return model.objects.filter(topic=topic)


def _exclude_soft_deleted(queryset, model):
    archived_ids = AdminAuditLog.objects.filter(
        entity_type=model.__name__,
        action=AdminAuditLog.Action.ARCHIVE,
        metadata__soft_deleted=True,
    ).values_list("entity_id", flat=True)
    return queryset.exclude(pk__in=[int(value) for value in archived_ids if str(value).isdigit()])


def _lock_rows(collection, topic, *, for_update=True):
    queryset = _exclude_soft_deleted(
        _resource_queryset(collection, topic), COLLECTIONS[collection][0]
    ).order_by("display_order", "pk")
    if for_update:
        queryset = queryset.select_for_update()
    return {row.pk: row for row in queryset}


def _clean(instance, location, exclude=None):
    try:
        instance.full_clean(exclude=exclude)
    except DjangoValidationError as error:
        details = error.message_dict if hasattr(error, "message_dict") else error.messages
        raise ApiValidationError({location: details}) from error


def _file_for(request, item, key_name, location):
    upload_key = item.get(key_name)
    if upload_key is None:
        return None
    if not isinstance(upload_key, str) or not upload_key:
        raise ApiValidationError({location: "The upload key must be a non-empty string."})
    upload = request.FILES.get(upload_key)
    if upload is None:
        raise ApiValidationError({location: f"Upload '{upload_key}' was not included."})
    return upload


def _sync_collection(request, collection, topic, rows):
    model, _, fields, parent = COLLECTIONS[collection]
    existing = _lock_rows(collection, topic)
    retained = set()
    saved = []
    seen = set()

    for index, item in enumerate(rows):
        location = f"topic.{collection}[{index}]"
        file_key_name = "image_upload_key" if collection == "content_blocks" else "file_upload_key"
        allowed = fields | RESOURCE_READ_ONLY_FIELDS | {file_key_name}
        _ensure_keys(item, allowed, location)
        item_id = item.get("id")
        if item_id is not None:
            try:
                item_id = int(item_id)
            except (TypeError, ValueError) as error:
                raise ApiValidationError({f"{location}.id": "ID must be an integer."}) from error
            if item_id in seen:
                raise ApiValidationError({f"{location}.id": "Duplicate resource IDs are not allowed."})
            seen.add(item_id)
            instance = existing.get(item_id)
            if instance is None:
                raise ApiValidationError({f"{location}.id": "This resource does not belong to the selected topic."})
            retained.add(item_id)
        else:
            instance = model()
            setattr(instance, parent, topic.module.course if parent == "course" else topic)
            if collection == "projects":
                instance.topic = topic
            elif collection in {"content_blocks", "interview_questions"}:
                instance.created_by = request.user

        updates = {key: value for key, value in item.items() if key in fields}
        if (
            collection == "content_blocks"
            and item.get("block_type", getattr(instance, "block_type", None)) == ContentBlock.BlockType.RICH_TEXT
            and "body" in updates
        ):
            updates["body"] = sanitize_rich_text(updates["body"])
        upload = _file_for(request, item, file_key_name, f"{location}.{file_key_name}")
        if upload is not None:
            file_field = "image" if collection == "content_blocks" else "file"
            if item_id is not None and instance.is_published:
                field = instance._meta.get_field(file_field)
                filename = field.generate_filename(instance, upload.name)
                updates[file_field] = field.storage.save(filename, upload, max_length=field.max_length)
            else:
                updates[file_field] = upload

        original_values = {field: getattr(instance, field) for field in updates}
        changed_fields = []
        for field, value in updates.items():
            if getattr(instance, field) != value:
                setattr(instance, field, value)
                changed_fields.append(field)

        _clean(instance, location)
        if item_id is None:
            instance.is_published = False
            instance.save()
            _audit(request, AdminAuditLog.Action.CREATE, model.__name__, instance.pk, {"source": "topic_editor"})
        elif instance.is_published:
            for field, value in original_values.items():
                setattr(instance, field, value)
            _record_pending_changes(request, instance, updates)
        elif changed_fields:
            instance.save()
            _audit(
                request,
                AdminAuditLog.Action.UPDATE,
                model.__name__,
                instance.pk,
                {"source": "topic_editor", "fields": sorted(set(changed_fields))},
            )
        saved.append(instance)

    for removed_id, instance in existing.items():
        if removed_id in retained:
            continue
        if instance.is_published:
            _stage_pending_deletion(request, instance)
            continue
        if collection == "assessments" and _assessment_has_history(instance):
            instance.is_published = False
            instance.save(update_fields=["is_published", "updated_at"])
            _audit(
                request,
                AdminAuditLog.Action.ARCHIVE,
                "Assessment",
                instance.pk,
                {"soft_deleted": True, "reason": "topic_editor_history"},
            )
        else:
            try:
                instance.delete()
            except ProtectedError as error:
                raise ApiValidationError({
                    f"topic.{collection}": f"{instance} is referenced by learner history and cannot be removed."
                }) from error
            _audit(request, AdminAuditLog.Action.DELETE, model.__name__, removed_id, {"source": "topic_editor"})

    return saved


def _assessment_has_history(assessment):
    if not assessment.pk:
        return False
    return (
        AssessmentAttempt.objects.filter(assessment=assessment).exists()
        or GuestAssessmentAttempt.objects.filter(assessment=assessment).exists()
    )


def _sync_question_options(question, option_data, location):
    if not isinstance(option_data, list) or len(option_data) != 4:
        raise ApiValidationError({location: "Each MCQ requires exactly four options."})
    if sum(bool(option.get("is_correct")) for option in option_data if isinstance(option, dict)) != 1:
        raise ApiValidationError({location: "Exactly one option must be marked correct."})
    existing = {option.pk: option for option in question.options.select_for_update().all()}
    retained = set()
    seen_ids = set()
    for index, data in enumerate(option_data):
        option_location = f"{location}[{index}]"
        _ensure_keys(data, OPTION_FIELDS | {"id"}, option_location)
        option_id = data.get("id")
        if option_id is not None:
            try:
                option_id = int(option_id)
            except (TypeError, ValueError) as error:
                raise ApiValidationError({f"{option_location}.id": "ID must be an integer."}) from error
            if option_id in seen_ids:
                raise ApiValidationError({f"{option_location}.id": "Duplicate option IDs are not allowed."})
            seen_ids.add(option_id)
            option = existing.get(option_id)
            if option is None:
                raise ApiValidationError({f"{option_location}.id": "This option does not belong to the selected question."})
            for field in OPTION_FIELDS:
                if field in data:
                    setattr(option, field, data[field])
            option.full_clean()
            option.save()
        else:
            option = MCQOption(question=question, **{key: value for key, value in data.items() if key in OPTION_FIELDS})
            option.full_clean()
            option.save()
        retained.add(option.pk)
    question.options.exclude(pk__in=retained).delete()


def _assessment_payload_matches(assessment, data):
    scalar_fields = {
        "title", "description", "passing_percentage", "time_limit_minutes", "max_attempts",
        "is_required", "shuffle_questions", "shuffle_options", "display_order",
    }
    if any(
        field in data and getattr(assessment, field) != data[field]
        for field in scalar_fields
    ):
        return False
    questions = list(assessment.questions.order_by("display_order", "pk"))
    submitted = data.get("questions")
    if not isinstance(submitted, list) or len(questions) != len(submitted):
        return False
    for question, item in zip(questions, submitted):
        if not isinstance(item, dict) or item.get("id") not in (question.pk, str(question.pk)):
            return False
        if any(
            field in item and getattr(question, field) != item[field]
            for field in QUESTION_FIELDS
        ):
            return False
        options = list(question.options.order_by("display_order", "pk"))
        submitted_options = item.get("options")
        if not isinstance(submitted_options, list) or len(options) != len(submitted_options):
            return False
        for option, option_item in zip(options, submitted_options):
            if not isinstance(option_item, dict) or option_item.get("id") not in (option.pk, str(option.pk)):
                return False
            if any(
                field in option_item and getattr(option, field) != option_item[field]
                for field in OPTION_FIELDS
            ):
                return False
    return True


def _sync_assessments(request, topic, rows):
    existing = {
        assessment.pk: assessment
        for assessment in _exclude_soft_deleted(
            Assessment.objects.filter(topic=topic), Assessment
        ).select_for_update().order_by("display_order", "pk")
    }
    retained = set()
    saved = []
    seen = set()
    scalar_fields = {
        "title", "description", "passing_percentage", "time_limit_minutes", "max_attempts",
        "is_required", "shuffle_questions", "shuffle_options", "display_order",
    }

    for index, data in enumerate(rows):
        location = f"topic.assessments[{index}]"
        _ensure_keys(
            data,
            scalar_fields | {"id", "questions"} | RESOURCE_READ_ONLY_FIELDS | {"topic"},
            location,
        )
        if not isinstance(data.get("questions", []), list):
            raise ApiValidationError({f"{location}.questions": "Expected a list."})
        assessment_id = data.get("id")
        if assessment_id is not None:
            try:
                assessment_id = int(assessment_id)
            except (TypeError, ValueError) as error:
                raise ApiValidationError({f"{location}.id": "ID must be an integer."}) from error
            if assessment_id in seen:
                raise ApiValidationError({f"{location}.id": "Duplicate assessment IDs are not allowed."})
            seen.add(assessment_id)
            assessment = existing.get(assessment_id)
            if assessment is None:
                raise ApiValidationError({f"{location}.id": "This assessment does not belong to the selected topic."})
            retained.add(assessment_id)
            if _assessment_has_history(assessment) and not _assessment_payload_matches(assessment, data):
                raise ApiValidationError({
                    f"{location}.id": "This assessment has learner attempts. Duplicate it to preserve historical results."
                })
            if assessment.is_published and not _assessment_payload_matches(assessment, data):
                _audit(
                    request,
                    AdminAuditLog.Action.UPDATE,
                    "Assessment",
                    assessment.pk,
                    {
                        "source": "topic_editor",
                        "pending_review": True,
                        "pending_assessment": copy.deepcopy(data),
                    },
                )
                saved.append(assessment)
                continue
            pending_log = _pending_editor_log("Assessment", assessment.pk)
            if pending_log and _assessment_payload_matches(assessment, data):
                _audit(
                    request,
                    AdminAuditLog.Action.UPDATE,
                    "Assessment",
                    assessment.pk,
                    {"source": "topic_editor", "pending_review": False},
                )
        else:
            assessment = Assessment(topic=topic)

        changed_fields = []
        for field in scalar_fields:
            if field in data and getattr(assessment, field) != data[field]:
                setattr(assessment, field, data[field])
                changed_fields.append(field)
        _clean(assessment, location)
        if assessment_id is None:
            assessment.is_published = False
            assessment.save()
            _audit(request, AdminAuditLog.Action.CREATE, "Assessment", assessment.pk, {"source": "topic_editor"})
        elif changed_fields and not _assessment_has_history(assessment):
            if assessment.is_published:
                assessment.is_published = False
                changed_fields.append("is_published")
            assessment.save()
            _audit(
                request,
                AdminAuditLog.Action.UPDATE,
                "Assessment",
                assessment.pk,
                {"source": "topic_editor", "fields": sorted(set(changed_fields))},
            )

        existing_questions = {
            question.pk: question
            for question in assessment.questions.select_for_update().order_by("display_order", "pk")
        }
        retained_questions = set()
        for question_index, question_data in enumerate(data.get("questions", [])):
            question_location = f"{location}.questions[{question_index}]"
            _ensure_keys(
                question_data,
                QUESTION_FIELDS | QUESTION_READ_ONLY_FIELDS | {"options"},
                question_location,
            )
            question_id = question_data.get("id")
            if question_id is not None:
                try:
                    question_id = int(question_id)
                except (TypeError, ValueError) as error:
                    raise ApiValidationError({f"{question_location}.id": "ID must be an integer."}) from error
                question = existing_questions.get(question_id)
                if question is None:
                    raise ApiValidationError({f"{question_location}.id": "This question does not belong to the selected assessment."})
                retained_questions.add(question_id)
            else:
                question = MCQQuestion(assessment=assessment)

            changed_question_fields = []
            for field in QUESTION_FIELDS:
                if field in question_data and getattr(question, field) != question_data[field]:
                    setattr(question, field, question_data[field])
                    changed_question_fields.append(field)
            _clean(question, question_location)
            question.save()
            if question_id is None:
                _audit(request, AdminAuditLog.Action.CREATE, "MCQQuestion", question.pk, {"source": "topic_editor"})
            elif changed_question_fields:
                _audit(
                    request,
                    AdminAuditLog.Action.UPDATE,
                    "MCQQuestion",
                    question.pk,
                    {"source": "topic_editor", "fields": sorted(changed_question_fields)},
                )
            _sync_question_options(
                question,
                question_data.get("options", []),
                f"{question_location}.options",
            )

        for removed_id, question in existing_questions.items():
            if removed_id not in retained_questions:
                question.delete()
                _audit(request, AdminAuditLog.Action.DELETE, "MCQQuestion", removed_id, {"source": "topic_editor"})

        saved.append(assessment)

    for removed_id, assessment in existing.items():
        if removed_id in retained:
            continue
        if assessment.is_published:
            _stage_pending_deletion(request, assessment)
            continue
        if _assessment_has_history(assessment):
            assessment.is_published = False
            assessment.save(update_fields=["is_published", "updated_at"])
            _audit(
                request,
                AdminAuditLog.Action.ARCHIVE,
                "Assessment",
                assessment.pk,
                {"soft_deleted": True, "reason": "topic_editor_history"},
            )
        else:
            assessment.delete()
            _audit(request, AdminAuditLog.Action.DELETE, "Assessment", removed_id, {"source": "topic_editor"})

    return saved


def _apply_pending_assessment(request, assessment):
    log = _pending_editor_log("Assessment", assessment.pk)
    if log is None:
        return
    data = log.metadata.get("pending_assessment")
    if not data:
        log.metadata = {**log.metadata, "pending_applied": True}
        log.save(update_fields=["metadata", "updated_at"])
        return

    _validate_assessments_preview(assessment.topic, [data])
    scalar_fields = {
        "title", "description", "passing_percentage", "time_limit_minutes", "max_attempts",
        "is_required", "shuffle_questions", "shuffle_options", "display_order",
    }
    for field in scalar_fields:
        if field in data:
            setattr(assessment, field, data[field])
    _clean(assessment, "assessment")
    assessment.save(update_fields=[*scalar_fields, "updated_at"])

    existing_questions = {
        question.pk: question
        for question in assessment.questions.select_for_update().order_by("display_order", "pk")
    }
    retained_questions = set()
    for question_index, question_data in enumerate(data.get("questions", [])):
        question_id = question_data.get("id")
        question = existing_questions.get(int(question_id)) if question_id is not None else None
        if question_id is not None and question is None:
            raise ApiValidationError({
                f"assessment.questions[{question_index}].id": "This question does not belong to the selected assessment."
            })
        if question is None:
            question = MCQQuestion(assessment=assessment)
        for field in QUESTION_FIELDS:
            if field in question_data:
                setattr(question, field, question_data[field])
        _clean(question, f"assessment.questions[{question_index}]")
        question.save()
        _sync_question_options(
            question,
            question_data.get("options", []),
            f"assessment.questions[{question_index}].options",
        )
        retained_questions.add(question.pk)

    for question_id, question in existing_questions.items():
        if question_id not in retained_questions:
            question.delete()

    log.metadata = {**log.metadata, "pending_applied": True}
    log.save(update_fields=["metadata", "updated_at"])


def _sync_topic(request, topic, data):
    proposed = {field: data[field] for field in TOPIC_FIELDS if field in data}
    if topic.is_published:
        original = {field: getattr(topic, field) for field in proposed}
        for field, value in proposed.items():
            setattr(topic, field, value)
        _clean(topic, "topic")
        for field, value in original.items():
            setattr(topic, field, value)
        _record_pending_changes(request, topic, proposed, "Topic")
        return

    changed = []
    for field, value in proposed.items():
        if getattr(topic, field) != value:
            setattr(topic, field, value)
            changed.append(field)
    if changed:
        topic.full_clean()
        topic.save()
        _audit(
            request,
            AdminAuditLog.Action.UPDATE,
            "Topic",
            topic.pk,
            {"source": "topic_editor", "fields": sorted(set(changed))},
        )


def _serialized_editor(topic, request):
    topic_payload = dict(AdminTopicSerializer(topic, context={"request": request}).data)
    topic_pending = _pending_editor_log("Topic", topic.pk)
    if topic_pending:
        topic_payload.update(topic_pending.metadata.get("pending_changes", {}))
        topic_payload["has_draft_changes"] = True
    topic_payload["pending_deletions"] = {}
    result = {
        "format_version": 1,
        "topic": topic_payload,
    }
    for collection, (model, serializer, _, _) in COLLECTIONS.items():
        queryset = _exclude_soft_deleted(
            _resource_queryset(collection, topic), model
        ).order_by("display_order", "id")
        serialized = []
        for row in queryset:
            if _is_pending_deletion(row):
                topic_payload["pending_deletions"].setdefault(collection, []).append(row.pk)
                continue
            pending = _pending_editor_log(model.__name__, row.pk)
            if pending:
                row = copy.copy(row)
                for field, value in pending.metadata.get("pending_changes", {}).items():
                    setattr(row, field, value)
            item = dict(serializer(row, context={"request": request}).data)
            if pending:
                item["has_draft_changes"] = True
            serialized.append(item)
        result["topic"][collection] = serialized
    assessments = _exclude_soft_deleted(
        Assessment.objects.filter(topic=topic), Assessment
    ).order_by("display_order", "id")
    result["topic"]["assessments"] = []
    for assessment in assessments:
        if _is_pending_deletion(assessment):
            topic_payload["pending_deletions"].setdefault("assessments", []).append(assessment.pk)
            continue
        item = dict(AdminAssessmentSerializer(assessment, context={"request": request}).data)
        pending = _pending_editor_log("Assessment", assessment.pk)
        if pending and pending.metadata.get("pending_assessment"):
            item = {**item, **pending.metadata["pending_assessment"]}
            item["is_published"] = assessment.is_published
            item["ever_published"] = bool(item.get("ever_published", assessment.is_published))
            item["has_draft_changes"] = True
        result["topic"]["assessments"].append(item)
    if any(topic_payload["pending_deletions"].values()):
        topic_payload["has_draft_changes"] = True
    return result


def _validate_editor_document(request, topic, payload, *, lock_existing=True):
    data = _editor_topic(payload, topic)
    for collection in COLLECTIONS:
        _sync_collection_preview(
            request,
            collection,
            topic,
            data[collection],
            lock_existing=lock_existing,
        )
    _validate_assessments_preview(topic, data["assessments"])
    return data


def _sync_collection_preview(request, collection, topic, rows, *, lock_existing=True):
    model, _, fields, parent = COLLECTIONS[collection]
    existing = _lock_rows(collection, topic, for_update=lock_existing)
    seen = set()
    for index, item in enumerate(rows):
        location = f"topic.{collection}[{index}]"
        file_key_name = "image_upload_key" if collection == "content_blocks" else "file_upload_key"
        _ensure_keys(item, fields | RESOURCE_READ_ONLY_FIELDS | {file_key_name}, location)
        item_id = item.get("id")
        instance = None
        if item_id is not None:
            try:
                item_id = int(item_id)
            except (TypeError, ValueError) as error:
                raise ApiValidationError({f"{location}.id": "ID must be an integer."}) from error
            if item_id in seen or item_id not in existing:
                raise ApiValidationError({f"{location}.id": "The ID is duplicated or does not belong to the selected topic."})
            seen.add(item_id)
            instance = existing[item_id]
        else:
            instance = model()
            setattr(instance, parent, topic.module.course if parent == "course" else topic)
            if collection == "projects":
                instance.topic = topic
            elif collection in {"content_blocks", "interview_questions"}:
                instance.created_by = request.user
        for field, value in item.items():
            if field in fields:
                setattr(instance, field, value)
        if (
            collection == "content_blocks"
            and item.get("block_type", getattr(instance, "block_type", None)) == ContentBlock.BlockType.RICH_TEXT
            and "body" in item
        ):
            instance.body = sanitize_rich_text(item["body"])
        upload = _file_for(request, item, file_key_name, f"{location}.{file_key_name}")
        if upload is not None:
            setattr(instance, "image" if collection == "content_blocks" else "file", upload)
        _clean(instance, location)


def _validate_assessments_preview(topic, rows):
    existing = {
        assessment.pk: assessment
        for assessment in _exclude_soft_deleted(
            Assessment.objects.filter(topic=topic), Assessment
        ).prefetch_related("questions__options")
    }
    seen = set()
    for index, data in enumerate(rows):
        location = f"topic.assessments[{index}]"
        _ensure_keys(
            data,
            {
                "id", "title", "description", "passing_percentage", "time_limit_minutes",
                "max_attempts", "is_required", "shuffle_questions", "shuffle_options",
                "display_order", "questions", "is_published", "ever_published", "topic",
            },
            location,
        )
        assessment_id = data.get("id")
        if assessment_id is not None:
            try:
                assessment_id = int(assessment_id)
            except (TypeError, ValueError) as error:
                raise ApiValidationError({f"{location}.id": "ID must be an integer."}) from error
            if assessment_id in seen or assessment_id not in existing:
                raise ApiValidationError({f"{location}.id": "The ID is duplicated or does not belong to the selected topic."})
            seen.add(assessment_id)
            assessment = existing[assessment_id]
            if _assessment_has_history(assessment) and not _assessment_payload_matches(assessment, data):
                raise ApiValidationError({
                    f"{location}.id": "This assessment has learner attempts. Duplicate it to preserve historical results."
                })
        else:
            assessment = Assessment(topic=topic)
        assessment_fields = {
            "title", "description", "passing_percentage", "time_limit_minutes", "max_attempts",
            "is_required", "shuffle_questions", "shuffle_options", "display_order",
        }
        for field in assessment_fields:
            if field in data:
                setattr(assessment, field, data[field])
        _clean(assessment, location)
        questions = data.get("questions", [])
        if not isinstance(questions, list):
            raise ApiValidationError({f"{location}.questions": "Expected a list."})
        if _assessment_has_history(assessment) and not _assessment_payload_matches(assessment, data):
            raise ApiValidationError({
                f"{location}.questions": "Questions for assessments with learner attempts cannot be changed."
            })
        existing_questions = {question.pk: question for question in assessment.questions.all()} if assessment.pk else {}
        seen_questions = set()
        for question_index, question_data in enumerate(questions):
            question_location = f"{location}.questions[{question_index}]"
            _ensure_keys(question_data, QUESTION_FIELDS | QUESTION_READ_ONLY_FIELDS | {"options"}, question_location)
            question_id = question_data.get("id")
            question = None
            if question_id is not None:
                try:
                    question_id = int(question_id)
                except (TypeError, ValueError) as error:
                    raise ApiValidationError({f"{question_location}.id": "ID must be an integer."}) from error
                if question_id in seen_questions or question_id not in existing_questions:
                    raise ApiValidationError({f"{question_location}.id": "The ID is duplicated or belongs to another assessment."})
                seen_questions.add(question_id)
                question = existing_questions[question_id]
            else:
                question = MCQQuestion(assessment=assessment)
            for field in QUESTION_FIELDS:
                if field in question_data:
                    setattr(question, field, question_data[field])
            _clean(question, question_location, exclude=["assessment"])
            option_data = question_data.get("options", [])
            if not isinstance(option_data, list) or len(option_data) != 4:
                raise ApiValidationError({f"{question_location}.options": "Each MCQ requires exactly four options."})
            if any(not isinstance(option, dict) for option in option_data):
                raise ApiValidationError({f"{question_location}.options": "Each option must be an object."})
            for option_index, option in enumerate(option_data):
                _ensure_keys(option, OPTION_FIELDS | {"id"}, f"{question_location}.options[{option_index}]")
                if not str(option.get("option_text", "")).strip():
                    raise ApiValidationError({
                        f"{question_location}.options[{option_index}].option_text": "Option text is required."
                    })
            if sum(bool(option.get("is_correct")) for option in option_data) != 1:
                raise ApiValidationError({f"{question_location}.options": "Exactly one option must be marked correct."})


class TopicEditorSaveView(APIView):
    permission_classes = [IsAuthenticated, IsContentManager]
    parser_classes = [JSONParser, MultiPartParser]

    @transaction.atomic
    def post(self, request, course_id, module_id, topic_id):
        topic = Topic.objects.select_for_update().select_related(
            "module__course__category",
        ).filter(pk=topic_id, module_id=module_id, module__course_id=course_id).first()
        if topic is None:
            return Response({"detail": "Topic not found in this course and module."}, status=status.HTTP_404_NOT_FOUND)
        if topic.module.course.status == Course.Status.ARCHIVED:
            return Response({"detail": "Restore the archived course before editing its topic."}, status=status.HTTP_400_BAD_REQUEST)
        payload = _read_payload(request)
        try:
            data = _validate_editor_document(request, topic, payload)
            _sync_topic(request, topic, data)
            for collection in COLLECTIONS:
                _sync_collection(request, collection, topic, data[collection])
            _sync_assessments(request, topic, data["assessments"])
        except IntegrityError as error:
            raise ApiValidationError({"detail": "Topic changes conflict with existing records. No changes were saved."}) from error
        _audit(request, AdminAuditLog.Action.UPDATE, "Topic", topic.pk, {"source": "topic_editor", "operation": "save"})
        return Response(_serialized_editor(topic, request))


class TopicEditorPreviewView(APIView):
    permission_classes = [IsAuthenticated, IsContentManager]
    parser_classes = [JSONParser, MultiPartParser]

    def post(self, request, course_id, module_id, topic_id):
        topic = Topic.objects.select_related("module__course").filter(
            pk=topic_id, module_id=module_id, module__course_id=course_id,
        ).first()
        if topic is None:
            return Response({"detail": "Topic not found in this course and module."}, status=status.HTTP_404_NOT_FOUND)
        payload = _read_payload(request)
        try:
            data = _validate_editor_document(
                request, topic, payload, lock_existing=False
            )
        except ApiValidationError as error:
            return Response({"valid": False, "errors": error.detail}, status=status.HTTP_400_BAD_REQUEST)
        counts = {
            "content_blocks": len(data["content_blocks"]),
            "code_examples": len(data["code_examples"]),
            "interview_questions": len(data["interview_questions"]),
            "practice_exercises": len(data["practice_exercises"]),
            "study_materials": len(data["study_materials"]),
            "assessments": len(data["assessments"]),
            "questions": sum(len(assessment.get("questions", [])) for assessment in data["assessments"]),
            "projects": len(data["projects"]),
        }
        return Response({"valid": True, "counts": counts, "warnings": []})


def _published_topic_resources(topic):
    resources = {
        "content_blocks": list(ContentBlock.objects.filter(topic=topic, is_published=True).order_by("display_order", "id")),
        "code_examples": list(CodeExample.objects.filter(topic=topic, is_published=True).order_by("display_order", "id")),
        "interview_questions": list(InterviewQuestion.objects.filter(topic=topic, is_published=True).order_by("display_order", "id")),
        "practice_exercises": list(PracticeExercise.objects.filter(topic=topic, is_published=True).order_by("display_order", "id")),
        "study_materials": list(StudyMaterial.objects.filter(topic=topic, is_published=True).order_by("display_order", "id")),
        "assessments": list(Assessment.objects.filter(topic=topic, is_published=True).order_by("display_order", "id")),
        "projects": list(MiniProject.objects.filter(topic=topic, is_published=True).order_by("display_order", "id")),
    }
    return resources


class TopicEditorPublishView(APIView):
    permission_classes = [IsAuthenticated, IsContentManager]

    @transaction.atomic
    def post(self, request, course_id, module_id, topic_id):
        topic = Topic.objects.select_for_update().select_related(
            "module__course__category",
        ).filter(pk=topic_id, module_id=module_id, module__course_id=course_id).first()
        if topic is None:
            return Response({"detail": "Topic not found in this course and module."}, status=status.HTTP_404_NOT_FOUND)
        course = topic.module.course
        module = topic.module
        if course.status == Course.Status.ARCHIVED or not course.category.is_active:
            return Response({"detail": "Restore the course and activate its category before publishing curriculum."}, status=status.HTTP_400_BAD_REQUEST)

        reviewed = request.data.get("reviewed", {})
        if not isinstance(reviewed, dict) or set(reviewed) - set(COLLECTIONS) - {"assessments"}:
            return Response({"reviewed": "Provide reviewed resource IDs by supported resource type."}, status=status.HTTP_400_BAD_REQUEST)

        selected = {}
        for collection in set(COLLECTIONS) | {"assessments"}:
            raw_ids = reviewed.get(collection, [])
            if not isinstance(raw_ids, list):
                return Response(
                    {f"reviewed.{collection}": "Provide a list of unique positive resource IDs."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            ids = []
            invalid_id = False
            for value in raw_ids:
                text = str(value).strip()
                if (
                    isinstance(value, bool)
                    or not isinstance(value, (int, str))
                    or not text.isdigit()
                    or len(text) > 19
                ):
                    invalid_id = True
                    break
                resource_id = int(text)
                if resource_id < 1 or resource_id > 9223372036854775807:
                    invalid_id = True
                    break
                ids.append(resource_id)
            if invalid_id:
                return Response(
                    {f"reviewed.{collection}": "Resource IDs must be positive integers."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if len(ids) != len(set(ids)):
                return Response({f"reviewed.{collection}": "Provide a list of unique resource IDs."}, status=status.HTTP_400_BAD_REQUEST)
            if collection == "assessments":
                model = Assessment
                queryset = model.objects.select_for_update().filter(topic=topic, pk__in=ids)
            else:
                model = COLLECTIONS[collection][0]
                queryset = model.objects.select_for_update().filter(pk__in=ids)
                parent = COLLECTIONS[collection][3]
                if parent == "course":
                    queryset = queryset.filter(course=course, topic=topic)
                else:
                    queryset = queryset.filter(topic=topic)
            rows = list(queryset)
            if len(rows) != len(ids):
                return Response({f"reviewed.{collection}": "A selected resource does not belong to this topic."}, status=status.HTTP_400_BAD_REQUEST)
            selected[collection] = rows

        _apply_pending_changes(topic, "topic", "Topic")
        for collection in COLLECTIONS:
            if collection == "assessments":
                continue
            for row in selected[collection]:
                if not _is_pending_deletion(row):
                    _apply_pending_changes(row, f"topic.{collection}")
        for assessment in selected["assessments"]:
            if not _is_pending_deletion(assessment):
                _apply_pending_assessment(request, assessment)

        module_was_published = module.is_published
        topic_was_published = topic.is_published
        module.is_published = True
        module.save(update_fields=["is_published", "updated_at"])
        topic.is_published = True
        topic.save(update_fields=["is_published", "updated_at"])
        newly_published = []
        for rows in selected.values():
            for row in rows:
                if _is_pending_deletion(row):
                    _apply_pending_deletion(row)
                    continue
                newly_published_row = not row.is_published
                if newly_published_row:
                    row.is_published = True
                try:
                    row.full_clean()
                except DjangoValidationError as error:
                    detail = error.message_dict if hasattr(error, "message_dict") else error.messages
                    raise ApiValidationError({"detail": detail}) from error
                if newly_published_row:
                    newly_published.append(row)
                    row.save(update_fields=["is_published", "updated_at"])

        resources = _published_topic_resources(topic)
        errors = []
        for collection, rows in resources.items():
            orders = [row.display_order for row in rows]
            if any(order < 1 for order in orders) or len(orders) != len(set(orders)):
                errors.append(f"{collection.replace('_', ' ').title()} must have positive, unique display orders.")
            for row in rows:
                try:
                    row.full_clean()
                except DjangoValidationError as error:
                    errors.extend(error.messages)
        if not (
            topic.introduction.strip()
            or topic.learning_objectives.strip()
            or resources["content_blocks"]
        ):
            errors.append("The topic needs an introduction, learning objectives, or published lesson content.")
        if topic.requires_assessment and not any(item.is_required for item in resources["assessments"]):
            errors.append("This topic requires a published required assessment.")
        for assessment in resources["assessments"]:
            try:
                validate_assessment_publication(assessment)
                assessment.full_clean()
            except (DjangoValidationError, ApiValidationError) as error:
                detail = getattr(error, "detail", None)
                errors.extend(
                    [str(value) for value in detail] if isinstance(detail, list)
                    else [str(detail or error)]
                )
        if errors:
            raise ApiValidationError({"detail": errors})

        if not module_was_published:
            _audit(request, AdminAuditLog.Action.PUBLISH, "Module", module.pk)
        if not topic_was_published:
            _audit(request, AdminAuditLog.Action.PUBLISH, "Topic", topic.pk)
        for row in newly_published:
            _audit(request, AdminAuditLog.Action.PUBLISH, row.__class__.__name__, row.pk)
        message = (
            "Reviewed topic updates are now available to learners."
            if course.status == Course.Status.PUBLISHED
            else "Topic updates approved. They will be available when the course is published."
        )
        return Response({
            "detail": message,
            "topic": AdminTopicSerializer(topic, context={"request": request}).data,
        })
