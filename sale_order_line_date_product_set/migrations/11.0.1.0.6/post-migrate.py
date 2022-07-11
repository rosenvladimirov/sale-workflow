# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo.api import Environment, SUPERUSER_ID

import logging
_logger = logging.getLogger(__name__)


def migrate(cr, version):
    env = Environment(cr, SUPERUSER_ID, {})
    product_set_ids = env['product.set'].search([('requested_date_id', '!=', False)])
    for line in product_set_ids:
        line.requested_date_id.write({
            'product_set_id': line.id
        })

    sale_order_ids = env['sale.order.line'].search([('product_set_id', '=', False)])
    for line in sale_order_ids:
        if len(line.requested_date_ids.ids) > 0:
            # requested_date_ids = line.requested_date_ids.filtered(lambda r: not r.product_set_id)
            # if requested_date_ids:
            #     for dates in requested_date_ids:
            #         dates.with_context({'force_product_set': True}).write({})
            #         # _logger.info('Force update dates %s' % dates.product_set_id.code)
            line.write({
                'product_set_id': line.requested_date_ids[0].product_set_id.id,
            })

