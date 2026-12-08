import re
import json

PROMPT_COMPONENT_CODE = '''import re
import json
from lfx.custom.custom_component.component import Component
from lfx.schema.message import Message

class PromptComponent(Component):
    display_name = 'Prompt Template'
    name = 'Prompt Template'

    async def build_prompt(self) -> Message:
        template_str = self.template.text if hasattr(self.template, 'text') else str(self.template or '')
        keys = re.findall(r'\\{([a-zA-Z0-9_]+)\\}', template_str)
        for k in set(keys):
            val = getattr(self, k, None)
            if val is None and hasattr(self, '_attributes'):
                val = self._attributes.get(k)
            if val is not None:
                if hasattr(val, 'text'):
                    val_str = val.text
                elif hasattr(val, 'data'):
                    val_str = json.dumps(val.data, ensure_ascii=False) if isinstance(val.data, (dict, list)) else str(val.data)
                elif isinstance(val, (dict, list)):
                    val_str = json.dumps(val, ensure_ascii=False)
                else:
                    val_str = str(val)
                template_str = template_str.replace(f"{{{k}}}", val_str)
        return Message(text=template_str)
'''

print("Code ready.")
