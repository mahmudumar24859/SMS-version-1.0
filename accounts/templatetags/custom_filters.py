from django import template

register = template.Library()

@register.filter
def get_subject_titles(subjects_with_term):
    return [subject.title for subject in subjects_with_term]

@register.filter
def dict_key(dictionary, key):
    return dictionary.get(key)

@register.filter(name='currency')
def currency(value):
    return "₦{:,.2f}".format(value)


@register.filter(name='add_class')
def add_class(field, css_class):
    return field.as_widget(attrs={"class": css_class})