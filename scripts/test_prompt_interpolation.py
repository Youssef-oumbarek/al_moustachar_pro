import re

class DummyMessage:
    def __init__(self, text):
        self.text = text

class DummyPromptComponent:
    def __init__(self, template, **kwargs):
        self.template = template
        for k, v in kwargs.items():
            setattr(self, k, v)
            
    def build_prompt(self):
        template_str = self.template.text if hasattr(self.template, 'text') else str(self.template or '')
        keys = re.findall(r'\{([a-zA-Z0-9_]+)\}', template_str)
        for k in set(keys):
            val = getattr(self, k, None)
            if val is not None:
                if hasattr(val, 'text'):
                    val_str = val.text
                elif hasattr(val, 'data'):
                    import json
                    val_str = json.dumps(val.data, ensure_ascii=False) if isinstance(val.data, (dict, list)) else str(val.data)
                else:
                    val_str = str(val)
                template_str = template_str.replace(f"{{{k}}}", val_str)
        return template_str

tmpl = 'Question: "{user_question}", Plan: {plan_json}'
comp = DummyPromptComponent(tmpl, user_question=DummyMessage("ما هي المتعة؟"), plan_json='{"sub_queries": ["متعة الطلاق"]}')
result = comp.build_prompt()
print("Result:")
print(result)
assert "ما هي المتعة؟" in result
assert "متعة الطلاق" in result
print("Success!")
