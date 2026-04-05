from django import forms
from django.conf import settings


class StyledFormMixin:
    def _apply_styles(self):
        for field in self.fields.values():
            css_class = 'input-field'
            if isinstance(field.widget, forms.FileInput):
                css_class = 'file-input'
            field.widget.attrs.setdefault('class', css_class)


class UploadFileForm(StyledFormMixin, forms.Form):
    file = forms.FileField()
    expiry_hours = forms.IntegerField(
        min_value=1,
        max_value=24 * 30,
        required=False,
        help_text='Leave blank to keep the file active until the download limit is reached.',
    )
    download_limit = forms.IntegerField(min_value=1, max_value=50, initial=1)
    access_password = forms.CharField(
        required=False,
        min_length=4,
        max_length=64,
        widget=forms.PasswordInput(render_value=False),
        help_text='Optional password required before download.',
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_styles()

    def clean_file(self):
        uploaded_file = self.cleaned_data['file']
        if uploaded_file.size > settings.SECURE_FILE_MAX_BYTES:
            raise forms.ValidationError('Files larger than 25 MB are not supported.')
        return uploaded_file


class DownloadPasswordForm(StyledFormMixin, forms.Form):
    password = forms.CharField(
        min_length=4,
        max_length=64,
        widget=forms.PasswordInput(render_value=False),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_styles()
