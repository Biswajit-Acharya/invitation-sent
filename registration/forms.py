from django import forms

from .models import RegistrationJob


class RegistrationJobForm(forms.ModelForm):
    apply_skip_rules = forms.BooleanField(
        label="Apply college/status skip rules",
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={"class": "checkbox-input"}),
    )

    class Meta:
        model = RegistrationJob
        fields = [
            "netlify_url",
            "excel_file",
            "start_row",
            "end_row",
            "pdf_filename_start_number",
            "pdf_filename_end_number",
            "output_folder",
            "apply_skip_rules",
        ]
        widgets = {
            "netlify_url": forms.URLInput(
                attrs={
                    "placeholder": "https://your-site.netlify.app/register",
                    "class": "form-control input",
                }
            ),
            "excel_file": forms.ClearableFileInput(attrs={"class": "form-control input"}),
            "start_row": forms.NumberInput(
                attrs={"min": "1", "class": "form-control input", "value": "101"}
            ),
            "end_row": forms.NumberInput(
                attrs={"min": "1", "class": "form-control input", "value": "200"}
            ),
            "pdf_filename_start_number": forms.NumberInput(
                attrs={"min": "1", "class": "form-control input", "placeholder": "5105"}
            ),
            "pdf_filename_end_number": forms.NumberInput(
                attrs={"min": "1", "class": "form-control input", "placeholder": "522"}
            ),
            "output_folder": forms.TextInput(
                attrs={
                    "placeholder": r"C:\Users\achar\Desktop\Invitation PDFs",
                    "class": "form-control input",
                }
            ),
        }

    def clean_excel_file(self):
        excel_file = self.cleaned_data["excel_file"]
        allowed = (".xlsx", ".xlsm")
        if not excel_file.name.lower().endswith(allowed):
            raise forms.ValidationError("Upload an .xlsx or .xlsm Excel file.")
        return excel_file

    def clean_output_folder(self):
        output_folder = self.cleaned_data["output_folder"].strip()
        output_folder = output_folder.strip('"').strip("'")
        if not output_folder:
            raise forms.ValidationError("Enter or paste an output folder path.")
        return output_folder

    def clean(self):
        cleaned_data = super().clean()
        start_row = cleaned_data.get("start_row")
        end_row = cleaned_data.get("end_row")
        if start_row and end_row and end_row < start_row:
            raise forms.ValidationError("End Excel row must be greater than or equal to start Excel row.")
        start_number = cleaned_data.get("pdf_filename_start_number")
        end_number = cleaned_data.get("pdf_filename_end_number")
        if start_number and end_number and end_number < start_number:
            raise forms.ValidationError("PDF filename end number must be greater than or equal to start number.")
        return cleaned_data


class SentPdfRemarkForm(forms.Form):
    excel_file = forms.FileField(
        widget=forms.ClearableFileInput(attrs={"class": "form-control input"})
    )
    pdf_folder = forms.CharField(
        widget=forms.TextInput(
            attrs={
                "placeholder": r"C:\Users\achar\Desktop\Sent PDFs",
                "class": "form-control input",
            }
        )
    )
    start_row = forms.IntegerField(
        min_value=1,
        required=False,
        widget=forms.NumberInput(
            attrs={"min": "1", "class": "form-control input", "placeholder": "2"}
        ),
    )
    end_row = forms.IntegerField(
        min_value=1,
        required=False,
        widget=forms.NumberInput(
            attrs={"min": "1", "class": "form-control input", "placeholder": "Leave blank for last row"}
        ),
    )

    def clean_excel_file(self):
        excel_file = self.cleaned_data["excel_file"]
        allowed = (".xlsx", ".xlsm")
        if not excel_file.name.lower().endswith(allowed):
            raise forms.ValidationError("Upload an .xlsx or .xlsm Excel file.")
        return excel_file

    def clean_pdf_folder(self):
        pdf_folder = self.cleaned_data["pdf_folder"].strip().strip('"').strip("'")
        if not pdf_folder:
            raise forms.ValidationError("Enter or paste the sent PDF folder path.")
        return pdf_folder

    def clean(self):
        cleaned_data = super().clean()
        start_row = cleaned_data.get("start_row")
        end_row = cleaned_data.get("end_row")
        if start_row and end_row and end_row < start_row:
            raise forms.ValidationError("End Excel row must be greater than or equal to start Excel row.")
        return cleaned_data
