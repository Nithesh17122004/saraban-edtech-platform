from django.db import transaction
from rest_framework import serializers
from .models import Question, QuestionOption


class QuestionOptionSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(required=False)

    class Meta:
        model = QuestionOption
        fields = ("id", "text", "is_correct", "position")


class QuestionSerializer(serializers.ModelSerializer):
    options = QuestionOptionSerializer(many=True, required=False)
    subject_name = serializers.CharField(source="subject.name", read_only=True)
    course_title = serializers.CharField(source="course.title", read_only=True)

    class Meta:
        model = Question
        fields = (
            "id", "scope", "question_type", "prompt", "explanation", "subject",
            "subject_name", "course", "course_title", "difficulty", "marks",
            "tags", "options", "created_by", "is_active", "created_at", "updated_at",
        )
        read_only_fields = ("id", "created_by", "created_at", "updated_at", "subject_name", "course_title", "is_active")

    def validate(self, attrs):
        attrs = super().validate(attrs)
        request = self.context["request"]
        institution = request.institution
        scope = attrs.get("scope", getattr(self.instance, "scope", None))
        question_type = attrs.get("question_type", getattr(self.instance, "question_type", None))
        subject = attrs.get("subject", getattr(self.instance, "subject", None))
        course = attrs.get("course", getattr(self.instance, "course", None))
        options = attrs.get("options", None)

        if scope == Question.Scope.SCHOOL:
            if institution.institution_type != "school" or not subject or course:
                raise serializers.ValidationError("School questions require a subject belonging to a school institution.")
            if subject.institution_id != institution.id:
                raise serializers.ValidationError({"subject": "Subject belongs to another institution."})
        elif scope == Question.Scope.CAMPUS:
            if institution.institution_type not in ("college", "university") or not course or subject:
                raise serializers.ValidationError("Campus questions require a course belonging to a college or university.")
            if course.institution_id != institution.id:
                raise serializers.ValidationError({"course": "Course belongs to another institution."})
        else:
            raise serializers.ValidationError({"scope": "Choose school or campus."})

        if options is not None:
            self._validate_options(question_type, options)
        elif self.instance and question_type != self.instance.question_type:
            self._validate_options(question_type, list(self.instance.options.values("text", "is_correct", "position")))
        if "marks" in attrs and attrs["marks"] <= 0:
            raise serializers.ValidationError({"marks": "Marks must be greater than zero."})
        return attrs

    @staticmethod
    def _validate_options(question_type, options):
        if question_type in (Question.Type.SINGLE_CHOICE, Question.Type.MULTIPLE_CHOICE):
            if len(options) < 2:
                raise serializers.ValidationError({"options": "Choice questions require at least two options."})
            correct = sum(1 for option in options if option.get("is_correct"))
            if question_type == Question.Type.SINGLE_CHOICE and correct != 1:
                raise serializers.ValidationError({"options": "Single-choice questions require exactly one correct option."})
            if question_type == Question.Type.MULTIPLE_CHOICE and correct < 1:
                raise serializers.ValidationError({"options": "Multiple-choice questions require at least one correct option."})
        elif question_type == Question.Type.TRUE_FALSE:
            if len(options) != 2 or sum(1 for option in options if option.get("is_correct")) != 1:
                raise serializers.ValidationError({"options": "True/false questions require two options and exactly one correct answer."})
            values = {option.get("text", "").strip().lower() for option in options}
            if values != {"true", "false"}:
                raise serializers.ValidationError({"options": "True/false options must be True and False."})
        elif question_type == Question.Type.SHORT_ANSWER and options:
            raise serializers.ValidationError({"options": "Short-answer questions cannot have options."})

    @transaction.atomic
    def create(self, validated_data):
        options = validated_data.pop("options", [])
        question = Question.objects.create(**validated_data)
        QuestionOption.objects.bulk_create([QuestionOption(question=question, **option) for option in options])
        return question

    @transaction.atomic
    def update(self, instance, validated_data):
        options = validated_data.pop("options", None)
        for key, value in validated_data.items():
            setattr(instance, key, value)
        instance.save()
        if options is not None:
            instance.options.all().delete()
            QuestionOption.objects.bulk_create([QuestionOption(question=instance, **option) for option in options])
        return instance
