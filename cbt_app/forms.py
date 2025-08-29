from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import Question, Choices



class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.is_staff = False 
        user.is_active = False 
        if commit:
            user.save()
        return user


class QuestionForm(forms.ModelForm):
    option1 = forms.CharField(max_length=255, required=True, label="Option 1")
    option2 = forms.CharField(max_length=255, required=True, label="Option 2")
    option3 = forms.CharField(max_length=255, required=True, label="Option 3")
    option4 = forms.CharField(max_length=255, required=True, label="Option 4")
    correct_option = forms.ChoiceField(
        choices=[("1", "Option 1"), ("2", "Option 2"), ("3", "Option 3"), ("4", "Option 4")],
        widget=forms.RadioSelect,
        label="Correct Answer"
    )

    class Meta:
        model = Question
        fields = ['exam', 'text', 'marks']   
        

    def save(self, commit=True):
        question = super().save(commit=False)
        if commit:
            question.save()
            
            question.choices.all().delete()

            option_texts = [
                self.cleaned_data['option1'],
                self.cleaned_data['option2'],
                self.cleaned_data['option3'],
                self.cleaned_data['option4'],
            ]

            choices_objs = []
            for idx, opt_text in enumerate(option_texts, start=1):
                choice = Choices.objects.create(
                    question=question,
                    text=opt_text,
                    is_correct=(str(idx) == self.cleaned_data['correct_option'])
                )
                choices_objs.append(choice)

           
            question.correct_option = [c for c in choices_objs if c.is_correct][0]
            question.save()
        return question
