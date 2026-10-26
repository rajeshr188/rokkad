from django.db import transaction
from django import forms
from django.utils.text import slugify
from django.utils.translation import gettext_lazy as _
from django_select2.forms import Select2Widget
from invitations.adapters import get_invitations_adapter
from invitations.exceptions import AlreadyAccepted, AlreadyInvited
from invitations.forms import CleanEmailMixin
from invitations.utils import get_invitation_model

from .models import Company, Membership, Role
from .services.role_policy import allowed_invitation_roles
from helpers.phone_verification import normalize_phone

Invitation = get_invitation_model()


class ArchiveWorkspaceForm(forms.Form):
    confirmation_name = forms.CharField(
        label=_("Workspace name"),
        help_text=_("Enter the workspace name exactly to confirm archiving."),
        strip=True,
    )

    def __init__(self, *args, workspace, **kwargs):
        self.workspace = workspace
        super().__init__(*args, **kwargs)
        self.fields["confirmation_name"].widget.attrs.update(
            {
                "class": "form-control",
                "autocomplete": "off",
                "placeholder": workspace.name,
            }
        )

    def clean_confirmation_name(self):
        value = self.cleaned_data["confirmation_name"]
        if value != self.workspace.name:
            raise forms.ValidationError(
                _("Enter the workspace name exactly as shown."),
            )
        return value


class CustomCleanEmailMixin:
    def validate_invitation(self, email):
        if Invitation.objects.filter(
            email__iexact=email,
            status=Invitation.Status.PENDING,
            accepted=False,
        ).exists():
            raise AlreadyInvited
        elif Invitation.objects.filter(
            email__iexact=email,
            status=Invitation.Status.ACCEPTED,
            accepted=True,
        ).exists():
            raise AlreadyAccepted
        # elif get_user_model().objects.filter(email__iexact=email):
        #     raise UserRegisteredEmail
        else:
            return True

    def clean_email(self):
        email = self.cleaned_data["email"]
        email = get_invitations_adapter().clean_email(email)

        errors = {
            "already_invited": _("This e-mail address has already been" " invited."),
            "already_accepted": _(
                "This e-mail address has already" " accepted an invite.",
            ),
            # "email_in_use": _("An active user is using this e-mail address"),
        }
        try:
            self.validate_invitation(email)
        except AlreadyInvited:
            raise forms.ValidationError(errors["already_invited"])
        except AlreadyAccepted:
            raise forms.ValidationError(errors["already_accepted"])
        # except UserRegisteredEmail:
        #     raise forms.ValidationError(errors["email_in_use"])
        return email


class CompanyInvitationForm(forms.ModelForm):
    email = forms.EmailField(
        label=_("E-mail"),
        required=True,
        widget=forms.TextInput(attrs={"type": "email", "size": "30"}),
        initial="",
    )
    # company = forms.ModelChoiceField(
    #     label=_("Company"),
    #     required=True,
    #     queryset=Company.objects.all(),
    #     widget=Select2Widget,
    # )
    role = forms.ModelChoiceField(
        label=_("Role"),
        required=True,
        queryset=Role.objects.all(),
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    class Meta:
        model = Invitation
        fields = (
            "email",
            # "company",
            "role",
            "inviter",
        )

    def __init__(self, *args, **kwargs):
        self.inviter = kwargs.pop("inviter", None)
        self.request = kwargs.pop("request", None)
        self.company = kwargs.pop("company", None)
        super(CompanyInvitationForm, self).__init__(*args, **kwargs)
        if self.inviter and self.company:
            self.fields["role"].queryset = allowed_invitation_roles(
                actor=self.inviter,
                workspace=self.company,
            )
        if self.inviter:
            # self.fields["company"].queryset = Company.objects.filter(owner=self.inviter)
            self.fields["inviter"].widget = forms.HiddenInput()
        if self.company:
            self.fields["company"] = forms.ModelChoiceField(
                queryset=Company.objects.filter(id=self.company.id),
                initial=self.company,
                widget=forms.HiddenInput(),
            )
        self.fields["role"].help_text = _(
            "Choose the access this person needs. Permissions come from this workspace's saved role settings."
        )
        self.fields["email"].widget.attrs.update(
            {"class": "form-control", "autocomplete": "email"}
        )

    def validate_invitation(self, email, company):
        if Invitation.objects.filter(
            email__iexact=email,
            company=company,
            status=Invitation.Status.PENDING,
            accepted=False,
        ).exists():
            raise AlreadyInvited
        elif Invitation.objects.filter(
            email__iexact=email,
            company=company,
            status=Invitation.Status.ACCEPTED,
            accepted=True,
        ).exists():
            raise AlreadyAccepted
        # elif get_user_model().objects.filter(email__iexact=email):
        #     raise UserRegisteredEmail
        else:
            return True

    def clean(self):
        cleaned_data = super().clean()
        email = cleaned_data.get("email")
        if not email:
            return cleaned_data
        company = self.company
        errors = {
            "already_invited": _(
                "This e-mail address has already been invited for this company."
            ),
            "already_accepted": _(
                "This e-mail address has already accepted an invite for this company."
            ),
        }

        try:
            self.validate_invitation(email, company)
        except AlreadyInvited:
            raise forms.ValidationError(errors["already_invited"])
        except AlreadyAccepted:
            raise forms.ValidationError(errors["already_accepted"])

        return cleaned_data

    @transaction.atomic
    def save(self, *args, **kwargs):
        email = self.cleaned_data.get("email")
        # company = self.cleaned_data.get("company")
        role = self.cleaned_data.get("role")
        company = self.company
        params = {
            "email": email,
            "company": company,
            "role": role,
            "inviter": self.inviter,
        }

        instance = Invitation.create(**params)
        instance.send_invitation(self.request)
        return instance


class InvitationAdminAddForm(forms.ModelForm, CleanEmailMixin):
    email = forms.EmailField(
        label=_("E-mail"),
        required=True,
        widget=forms.TextInput(attrs={"type": "email", "size": "30"}),
    )
    role = forms.ModelChoiceField(
        label=_("Role"),
        required=True,
        queryset=Role.objects.all(),
        widget=Select2Widget,
    )

    @transaction.atomic
    def save(self, *args, **kwargs):
        cleaned_data = super().clean()
        email = cleaned_data.get("email")
        company = cleaned_data.get("company")
        role = cleaned_data.get("role")
        params = {
            "email": email,
            "company": company,
            "role": role,
        }
        if cleaned_data.get("inviter"):
            params["inviter"] = cleaned_data.get("inviter")
        instance = Invitation.create(**params)
        instance.send_invitation(self.request)
        super().save(*args, **kwargs)
        return instance

    class Meta:
        model = Invitation
        fields = ("email", "inviter", "company", "role")


class InvitationAdminChangeForm(forms.ModelForm):
    class Meta:
        model = Invitation
        fields = "__all__"


class ColorInput(forms.TextInput):
    input_type = "color"


class CompanyForm(forms.ModelForm):
    name = forms.CharField(label=_("Business Name"), required=True)
    logo = forms.ImageField(label=_("Logo"), required=False)
    theme = forms.CharField(label=_("Theme"), required=False, widget=ColorInput)
    business_phone = forms.CharField(label=_("Business contact number"), required=False)
    whatsapp_phone = forms.CharField(
        label=_("WhatsApp business sender number"),
        required=False,
        help_text=_(
            "Leave blank to use the business contact number. This is separate from your personal number."
        ),
    )
    # theme = forms.CharField(label=_("Theme"), required=False, widget=forms.TextInput(attrs={'type': 'color'}))

    class Meta:
        model = Company
        fields = ("name", "business_phone", "whatsapp_phone", "logo", "theme")
        # widgets = {
        #     "theme": ColorWidget,
        # }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control"
        self.fields["name"].widget.attrs["autocomplete"] = "organization"
        for name in ("business_phone", "whatsapp_phone"):
            self.fields[name].widget.attrs.update(
                {"inputmode": "tel", "autocomplete": "tel"}
            )
        self.fields["theme"].label = _("Brand colour")
        self.fields["logo"].help_text = _(
            "Optional. If a submission fails, select the new image again before saving."
        )

    def clean_name(self):
        name = self.cleaned_data.get("name")
        if name:
            # Check if the form is updating an existing instance
            if self.instance.pk:
                # Allow the current instance's name
                if (
                    Company.all_objects.filter(name=name)
                    .exclude(pk=self.instance.pk)
                    .exists()
                ):
                    raise forms.ValidationError(
                        "Company with this name already exists."
                    )
            else:
                # Check for new instances
                if Company.all_objects.filter(name=name).exists():
                    raise forms.ValidationError(
                        "Company with this name already exists."
                    )
        return name

    def clean_business_phone(self):
        return normalize_phone(self.cleaned_data.get("business_phone"))

    def clean_whatsapp_phone(self):
        return normalize_phone(self.cleaned_data.get("whatsapp_phone"))

    def clean(self):
        cleaned_data = super().clean()
        name = cleaned_data.get("name")
        if name and not slugify(name).replace("-", "_"):
            raise forms.ValidationError(
                "Business name must contain letters or numbers for workspace setup."
            )
        return cleaned_data


class MembershipForm(forms.ModelForm):
    class Meta:
        model = Membership
        fields = ("user", "company", "role")


class MembershipRoleForm(forms.Form):
    role = forms.ChoiceField(
        label=_("Role"), widget=forms.Select(attrs={"class": "form-select"})
    )

    def __init__(self, *args, roles, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["role"].choices = [(role.id, role.name) for role in roles]
