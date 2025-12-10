from drf_yasg.inspectors import SwaggerAutoSchema


class CustomAutoSchema(SwaggerAutoSchema):
    def get_tags(self, operation_keys=None):
        tags = getattr(self.view, "swagger_tags", None)
        if tags:
            return tags

        operation_keys = operation_keys or self.operation_keys

        tag_mapping = {
            "auth": "Authentication",
            "products": "Products",
            "orders": "Orders",
        }

        for key in operation_keys:
            if key in tag_mapping:
                return [tag_mapping[key]]

        if operation_keys:
            return [operation_keys[0].replace("_", " ").title()]

        return ["Default"]
