from rest_framework import serializers
from .models import Assessment, AssessmentQuestion, AssessmentAttempt
from question_bank.models import Question


class AssessmentItemReadSerializer(serializers.ModelSerializer):
    question_id = serializers.UUIDField(source="question.id", read_only=True)
    prompt = serializers.CharField(source="question.prompt", read_only=True)
    question_type = serializers.CharField(source="question.question_type", read_only=True)
    options = serializers.SerializerMethodField()

    class Meta:
        model = AssessmentQuestion
        fields = ("id", "question_id", "prompt", "question_type", "position", "marks", "options")

    def get_options(self, obj):
        return [{"id": str(option.id), "text": option.text, "position": option.position}
                for option in obj.question.options.all()]


class AssessmentSerializer(serializers.ModelSerializer):
    question_ids = serializers.ListField(child=serializers.UUIDField(), write_only=True, required=False)
    items = AssessmentItemReadSerializer(many=True, read_only=True)
    total_marks = serializers.SerializerMethodField()

    class Meta:
        model = Assessment
        fields = ("id", "scope", "title", "instructions", "duration_minutes", "max_attempts",
                  "is_published", "question_ids", "items", "total_marks", "created_by", "created_at", "updated_at")
        read_only_fields = ("id", "is_published", "created_by", "created_at", "updated_at")

    def get_total_marks(self, obj):
        return sum((item.marks for item in obj.items.all()), 0)

    def validate(self, attrs):
        scope = attrs.get("scope", getattr(self.instance, "scope", None))
        ids = attrs.get("question_ids")
        if ids is not None:
            if len(ids) != len(set(ids)):
                raise serializers.ValidationError({"question_ids": "Duplicate questions are not allowed."})
            questions = list(Question.objects.filter(
                id__in=ids, institution=self.context["request"].institution, is_active=True, scope=scope
            ))
            if len(questions) != len(ids):
                raise serializers.ValidationError({"question_ids": "Every question must be active and belong to this institution and assessment scope."})
            if not questions:
                raise serializers.ValidationError({"question_ids": "Add at least one question."})
        if attrs.get("duration_minutes", getattr(self.instance, "duration_minutes", 1)) < 1:
            raise serializers.ValidationError({"duration_minutes": "Duration must be at least one minute."})
        if attrs.get("max_attempts", getattr(self.instance, "max_attempts", 1)) < 1:
            raise serializers.ValidationError({"max_attempts": "At least one attempt is required."})
        return attrs

    def create(self, validated_data):
        ids = validated_data.pop("question_ids", [])
        assessment = Assessment.objects.create(**validated_data)
        questions = {str(q.id): q for q in Question.objects.filter(id__in=ids)}
        AssessmentQuestion.objects.bulk_create([
            AssessmentQuestion(assessment=assessment, question=questions[str(qid)], position=i, marks=questions[str(qid)].marks)
            for i, qid in enumerate(ids)
        ])
        return assessment

    def update(self, instance, validated_data):
        ids = validated_data.pop("question_ids", None)
        if instance.is_published and ids is not None:
            raise serializers.ValidationError({"question_ids": "Unpublish the assessment before changing its questions."})
        for key, value in validated_data.items():
            setattr(instance, key, value)
        instance.save()
        if ids is not None:
            questions = {str(q.id): q for q in Question.objects.filter(id__in=ids)}
            instance.items.all().delete()
            AssessmentQuestion.objects.bulk_create([
                AssessmentQuestion(assessment=instance, question=questions[str(qid)], position=i, marks=questions[str(qid)].marks)
                for i, qid in enumerate(ids)
            ])
        return instance


class AssessmentAttemptSerializer(serializers.ModelSerializer):
    assessment_title = serializers.CharField(source="assessment.title", read_only=True)

    class Meta:
        model = AssessmentAttempt
        fields = ("id", "assessment", "assessment_title", "attempt_number", "status", "started_at",
                  "submitted_at", "score", "max_score", "needs_manual_review")
        read_only_fields = fields
