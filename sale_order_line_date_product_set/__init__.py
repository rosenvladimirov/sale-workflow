from . import models
from odoo.api import Environment, SUPERUSER_ID


def post_init_hook(cr, registry):
    env = Environment(cr, SUPERUSER_ID, {})
    for line in env['sale.order.line'].search([]):
        if len(line.requested_date_ids.ids) > 0:
            requested_date_ids = line.requested_date_ids
            requested_date_ids.with_context(force_product_set=True).write({})
            line.product_set_id = line.requested_date_ids[0].product_set_id
            product_set_id = line.order_id.sets_line.filtered(lambda r: r.product_set_id == line.product_set_id)
            if product_set_id:
                product_set_id.quantity = sum([x.product_uom_qty for x in line.order_id.order_line])
